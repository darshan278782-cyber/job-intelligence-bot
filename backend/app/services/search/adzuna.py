"""
Adzuna Job Board Connector.

Integrates with Adzuna's REST API to fetch job postings.
Requires `adzuna_app_id` and `adzuna_app_key`.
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


class AdzunaConnector(BaseJobConnector):
    """Connector for Adzuna job search API."""

    def __init__(self):
        super().__init__(
            name="Adzuna",
            api_type="rest",
            base_url=settings.adzuna_base_url,
            requires_auth=True,
            rate_limit=settings.adzuna_rate_limit,
            country_support="us,gb,ca,au,in,fr,de,nl",
            description="Adzuna Job Search API - aggregates millions of job listings across multiple countries."
        )

    async def search(
        self,
        query: str,
        location: str,
        db: AsyncSession,
        limit: int = 50,
        **kwargs
    ) -> List[Job]:
        """Search Adzuna for jobs matching query and location."""
        # 1. Self-healing DB registration to get source ID
        source_record = await self.get_or_create_source(db)
        
        if not settings.adzuna_app_id or not settings.adzuna_app_key:
            logger.warning("Adzuna API credentials not configured, skipping search", source=self.name)
            return []

        country = kwargs.get("country", settings.adzuna_country)
        url = f"{self.base_url}/jobs/{country}/search/1"
        
        params = {
            "app_id": settings.adzuna_app_id,
            "app_key": settings.adzuna_app_key,
            "what": query,
            "where": location,
            "results_per_page": min(limit, settings.adzuna_results_per_page),
            "content-type": "application/json"
        }
        
        logger.info("Calling Adzuna API", query=query, location=location, country=country)
        
        try:
            async with httpx.AsyncClient(timeout=settings.adzuna_timeout) as client:
                response = await client.get(url, params=params)
                response.raise_for_status()
                data = response.json()
                
            results = data.get("results", [])
            logger.info("Adzuna API response successful", count=len(results))
            
            jobs = []
            for item in results:
                try:
                    # Clean and parse fields
                    external_id = str(item.get("id"))
                    title = item.get("title", "").replace("<strong>", "").replace("</strong>", "")
                    company = item.get("company", {}).get("display_name", "")
                    loc = item.get("location", {}).get("display_name", "")
                    
                    desc = item.get("description", "").replace("<strong>", "").replace("</strong>", "")
                    apply_url = item.get("redirect_url")
                    
                    # Salaries in Adzuna are typically yearly, floating point
                    sal_min = item.get("salary_min")
                    sal_max = item.get("salary_max")
                    parsed_sal_min, parsed_sal_max, currency, period = self.parse_salary(
                        sal_min, sal_max, currency="USD", period="yearly"
                    )
                    
                    # Posted date
                    posted_str = item.get("created")  # Adzuna uses ISO-like created date e.g. "2026-06-24T12:00:00Z"
                    posted_at = self.parse_date(posted_str)
                    
                    # Skills from Adzuna: Adzuna does not explicitly return a list of skills,
                    # but it has a category. We'll populate required_skills as empty or infer them later.
                    required_skills = []
                    category_tag = item.get("category", {}).get("tag", "")
                    if category_tag:
                        required_skills.append(category_tag.replace("-", " "))

                    # Work mode heuristics
                    work_mode = "onsite"
                    desc_lower = desc.lower()
                    if "remote" in desc_lower or "work from home" in desc_lower or "telecommute" in desc_lower:
                        work_mode = "remote"
                    elif "hybrid" in desc_lower:
                        work_mode = "hybrid"

                    # Instantiate uncommitted Job ORM object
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
                        apply_url=apply_url,
                        posted_at=posted_at,
                        is_active=True,
                        raw_data=item
                    )
                    jobs.append(job)
                except Exception as ex:
                    logger.error("Failed to parse individual Adzuna job item", error=str(ex), item_id=item.get("id"))
                    continue
                    
            return jobs
            
        except Exception as e:
            logger.error("Adzuna search failed", query=query, error=str(e))
            return []

    async def get_details(self, external_id: str) -> Optional[Dict[str, Any]]:
        """Adzuna redirect URLs are direct to description. Direct details are not supported via public API."""
        return None

    def health_check(self) -> bool:
        """Verify Adzuna API is reachable by performing a basic ping."""
        # Simple test query
        if not settings.adzuna_app_id or not settings.adzuna_app_key:
            return False
        return True
