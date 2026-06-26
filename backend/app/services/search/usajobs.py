"""
USAJobs Board Connector.

Integrates with USAJobs REST API.
Requires `usajobs_api_key` and `usajobs_email` (which acts as the User-Agent).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.settings import settings
from app.models.job import Job
from app.services.search.base import BaseJobConnector
from app.utils.logger import structlog

logger = structlog.get_logger(__name__)


class USAJobsConnector(BaseJobConnector):
    """Connector for USAJobs API."""

    def __init__(self):
        super().__init__(
            name="USAJobs",
            api_type="rest",
            base_url=settings.usajobs_base_url,
            requires_auth=True,
            rate_limit=120,  # USAJobs rate limit is typically quite generous
            country_support="us",
            description="USAJobs API - the US Federal Government's official job list. Ideal for public sector roles."
        )

    async def search(
        self,
        query: str,
        location: str,
        db: AsyncSession,
        limit: int = 50,
        **kwargs
    ) -> List[Job]:
        """Search USAJobs for federal jobs matching query and location."""
        # 1. Self-healing DB registration to get source ID
        source_record = await self.get_or_create_source(db)
        
        if not settings.usajobs_api_key or not settings.usajobs_email:
            logger.warning("USAJobs API credentials not configured, skipping search", source=self.name)
            return []

        url = f"{self.base_url}/search"
        
        headers = {
            "Authorization-Key": settings.usajobs_api_key,
            "User-Agent": settings.usajobs_email,
            "Host": "data.usajobs.gov"
        }
        
        params = {
            "Keyword": query,
            "LocationName": location,
            "ResultsPerPage": min(limit, settings.usajobs_results_per_page)
        }
        
        logger.info("Calling USAJobs API", query=query, location=location)
        
        try:
            async with httpx.AsyncClient(timeout=settings.usajobs_timeout) as client:
                response = await client.get(url, headers=headers, params=params)
                response.raise_for_status()
                data = response.json()
                
            search_result = data.get("SearchResult", {})
            results = search_result.get("SearchResultItems", [])
            logger.info("USAJobs API response successful", count=len(results))
            
            jobs = []
            for item in results:
                try:
                    descriptor = item.get("MatchedObjectDescriptor", {})
                    
                    external_id = descriptor.get("PositionID")
                    if not external_id:
                        continue
                        
                    title = descriptor.get("PositionTitle", "")
                    company = descriptor.get("OrganizationName", "")
                    
                    # Resolve location
                    locations_list = descriptor.get("PositionLocation", [])
                    loc_name = "United States"
                    if locations_list:
                        primary_loc = locations_list[0]
                        loc_name = primary_loc.get("LocationName", "")
                        
                    # Description
                    summary = descriptor.get("UserArea", {}).get("Details", {}).get("JobSummary", "")
                    desc = descriptor.get("QualificationSummary", "") + "\n\n" + summary
                    
                    # Apply Link
                    apply_url = descriptor.get("PositionURI")
                    
                    # Salaries in USAJobs
                    remuneration = descriptor.get("PositionRemuneration", [{}])[0]
                    sal_min = remuneration.get("MinimumRange")
                    sal_max = remuneration.get("MaximumRange")
                    sal_curr = remuneration.get("Description", "USD")  # USAJobs uses Description for currency, e.g. "Without compensation" or "USD"
                    sal_period = remuneration.get("RateIntervalCode", "yearly").lower()  # Per Hour, Per Year
                    
                    if "hour" in sal_period:
                        sal_period = "hourly"
                    elif "month" in sal_period:
                        sal_period = "monthly"
                    else:
                        sal_period = "yearly"
                        
                    parsed_sal_min, parsed_sal_max, currency, period = self.parse_salary(
                        sal_min, sal_max, currency="USD" if sal_curr == "USD" or not sal_curr else sal_curr, period=sal_period
                    )
                    
                    # Job Categories / Skills
                    job_category = descriptor.get("JobCategory", [{}])[0].get("Name", "")
                    required_skills = [job_category] if job_category else []
                    
                    # Posted date
                    posted_str = descriptor.get("PublicationStartDate")
                    posted_at = self.parse_date(posted_str)
                    
                    # Remote / Work mode
                    telework = descriptor.get("UserArea", {}).get("Details", {}).get("TeleworkEligible", False)
                    work_mode = "remote" if telework else "onsite"
                    
                    job = Job(
                        source_id=source_record.id,
                        external_id=external_id,
                        title=title,
                        company=company,
                        location=loc_name,
                        work_mode=work_mode,
                        salary_min=parsed_sal_min,
                        salary_max=parsed_sal_max,
                        salary_currency=currency,
                        salary_period=period,
                        description=desc,
                        description_summary=desc[:300] + "..." if len(desc) > 300 else desc,
                        required_skills=required_skills,
                        apply_url=apply_url,
                        posted_at=posted_at,
                        is_active=True,
                        raw_data=item
                    )
                    jobs.append(job)
                except Exception as ex:
                    logger.error("Failed to parse individual USAJobs job item", error=str(ex), item_id=item.get("MatchedObjectDescriptor", {}).get("PositionID"))
                    continue
                    
            return jobs
            
        except Exception as e:
            logger.error("USAJobs search failed", query=query, error=str(e))
            return []

    async def get_details(self, external_id: str) -> Optional[Dict[str, Any]]:
        """USAJobs details are fully available in the search payload."""
        return None

    def health_check(self) -> bool:
        """Verify USAJobs API is reachable."""
        if not settings.usajobs_api_key or not settings.usajobs_email:
            return False
        return True
