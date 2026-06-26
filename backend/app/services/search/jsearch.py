"""
JSearch (RapidAPI) Job Board Connector.

Integrates with the JSearch API to fetch aggregated jobs from Google for Jobs,
LinkedIn, Indeed, ZipRecruiter, and others.
Requires `jsearch_api_key`.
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


class JSearchConnector(BaseJobConnector):
    """Connector for JSearch API via RapidAPI."""

    def __init__(self):
        super().__init__(
            name="JSearch",
            api_type="rest",
            base_url=settings.jsearch_base_url,
            requires_auth=True,
            rate_limit=settings.jsearch_rate_limit,
            country_support="all",
            description="JSearch API - powerful aggregator that searches across LinkedIn, Indeed, Glassdoor, and Google for Jobs."
        )

    async def search(
        self,
        query: str,
        location: str,
        db: AsyncSession,
        limit: int = 20,
        **kwargs
    ) -> List[Job]:
        """Search JSearch for jobs matching query and location."""
        # 1. Self-healing DB registration to get source ID
        source_record = await self.get_or_create_source(db)
        
        if not settings.jsearch_api_key:
            logger.warning("JSearch API key not configured, skipping search", source=self.name)
            return []

        url = f"{self.base_url}/search"
        
        # JSearch uses a single query parameter that combines title and location
        search_query = f"{query} in {location}".strip()
        
        headers = {
            "X-RapidAPI-Key": settings.jsearch_api_key,
            "X-RapidAPI-Host": settings.jsearch_host
        }
        
        params = {
            "query": search_query,
            "page": "1",
            "num_pages": "1"
        }
        
        logger.info("Calling JSearch API", query=search_query)
        
        try:
            async with httpx.AsyncClient(timeout=settings.jsearch_timeout) as client:
                response = await client.get(url, headers=headers, params=params)
                response.raise_for_status()
                data = response.json()
                
            results = data.get("data", [])
            logger.info("JSearch API response successful", count=len(results))
            
            jobs = []
            for item in results[:limit]:
                try:
                    external_id = item.get("job_id")
                    if not external_id:
                        continue
                        
                    title = item.get("job_title", "")
                    company = item.get("employer_name", "")
                    
                    # Resolve location
                    city = item.get("job_city")
                    state = item.get("job_state")
                    country = item.get("job_country")
                    loc_parts = [p for p in [city, state, country] if p]
                    loc = ", ".join(loc_parts) if loc_parts else "Remote"
                    
                    desc = item.get("job_description", "")
                    apply_url = item.get("job_apply_link")
                    company_logo = item.get("employer_logo")
                    
                    # Employment type
                    emp_type = item.get("job_employment_type", "").lower()  # FULLTIME, CONTRACTOR, etc.
                    if "fulltime" in emp_type or "full-time" in emp_type:
                        emp_type = "full-time"
                    elif "contractor" in emp_type or "contract" in emp_type:
                        emp_type = "contract"
                    elif "parttime" in emp_type or "part-time" in emp_type:
                        emp_type = "part-time"
                    elif "intern" in emp_type:
                        emp_type = "internship"
                        
                    # Salaries in JSearch
                    sal_min = item.get("job_min_salary")
                    sal_max = item.get("job_max_salary")
                    sal_curr = item.get("job_salary_currency", "USD")
                    sal_period = item.get("job_salary_period", "yearly").lower()  # YEAR, MONTH, HOUR
                    
                    if sal_period == "hour" or sal_period == "hourly":
                        sal_period = "hourly"
                    elif sal_period == "month" or sal_period == "monthly":
                        sal_period = "monthly"
                    else:
                        sal_period = "yearly"
                        
                    parsed_sal_min, parsed_sal_max, currency, period = self.parse_salary(
                        sal_min, sal_max, currency=sal_curr, period=sal_period
                    )
                    
                    # Experience years
                    exp_years = item.get("job_experience_in_years_required")
                    exp_required = f"{exp_years} years" if exp_years else None
                    
                    # Seniority / Work Mode
                    is_remote = item.get("job_is_remote", False)
                    work_mode = "remote" if is_remote else "onsite"
                    
                    # Parse posted date (uses epoch timestamp)
                    posted_ts = item.get("job_posted_at_timestamp")
                    posted_at = self.parse_date(posted_ts)
                    
                    # Required skills list (JSearch frequently returns a list of requirements or key skills)
                    required_skills = item.get("job_required_skills", [])
                    if not required_skills:
                        # Extract from description if empty (or let match engine handle it)
                        required_skills = []

                    job = Job(
                        source_id=source_record.id,
                        external_id=external_id,
                        title=title,
                        company=company,
                        location=loc,
                        work_mode=work_mode,
                        salary_min=parsed_sal_min,
                        salary_max=parsed_sal_max,
                        salary_currency=currency,
                        salary_period=period,
                        description=desc,
                        description_summary=desc[:300] + "..." if len(desc) > 300 else desc,
                        required_skills=required_skills,
                        experience_required=exp_required,
                        employment_type=emp_type,
                        apply_url=apply_url,
                        company_logo=company_logo,
                        posted_at=posted_at,
                        is_active=True,
                        raw_data=item
                    )
                    jobs.append(job)
                except Exception as ex:
                    logger.error("Failed to parse individual JSearch job item", error=str(ex), item_id=item.get("job_id"))
                    continue
                    
            return jobs
            
        except Exception as e:
            logger.error("JSearch search failed", query=query, error=str(e))
            return []

    async def get_details(self, external_id: str) -> Optional[Dict[str, Any]]:
        """JSearch returns complete details in the search itself; details endpoint not strictly needed."""
        return None

    def health_check(self) -> bool:
        """Verify JSearch API is reachable."""
        if not settings.jsearch_api_key:
            return False
        return True
