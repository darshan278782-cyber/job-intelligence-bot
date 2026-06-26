"""
Lever Job Board Connector.

Integrates with Lever's Public Postings API to fetch job postings
for a set of configured company slugs.
No authentication required.
"""

from __future__ import annotations

import asyncio
from typing import Any, Dict, List, Optional
import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.settings import settings
from app.models.job import Job
from app.services.search.base import BaseJobConnector
from app.utils.logger import structlog

logger = structlog.get_logger(__name__)

# Default high-profile tech company slugs to search
DEFAULT_LEVER_SLUGS = ["lever", "palantir", "netflix", "hotjar", "vercel", "sentry", "auth0", "coursera"]


class LeverConnector(BaseJobConnector):
    """Connector for Lever Public Postings API."""

    def __init__(self):
        super().__init__(
            name="Lever",
            api_type="rest",
            base_url=settings.lever_base_url,
            requires_auth=False,
            rate_limit=180,  # Lever public api is highly rate-resilient
            country_support="all",
            description="Lever Public Postings API - fetches real-time jobs directly from top companies' Lever accounts."
        )

    async def search(
        self,
        query: str,
        location: str,
        db: AsyncSession,
        limit: int = 50,
        **kwargs
    ) -> List[Job]:
        """Search Lever postings for jobs matching query and location."""
        # 1. Self-healing DB registration to get source ID
        source_record = await self.get_or_create_source(db)
        
        # Get company slugs from settings, fallback to defaults
        slugs = settings.lever_company_slugs or DEFAULT_LEVER_SLUGS
        logger.info("Starting Lever postings search", company_count=len(slugs), query=query, location=location)

        # Query all companies in parallel
        tasks = [self._fetch_company_jobs(slug, query, location, source_record.id, limit) for slug in slugs]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        jobs = []
        for res in results:
            if isinstance(res, list):
                jobs.extend(res)
            elif isinstance(res, Exception):
                logger.error("Lever postings task failed", error=str(res))
                
        logger.info("Lever multi-company search complete", total_found=len(jobs))
        return jobs[:limit]

    async def _fetch_company_jobs(
        self,
        company_slug: str,
        query: str,
        location: str,
        source_id: int,
        limit: int
    ) -> List[Job]:
        """Fetch and filter jobs for a single Lever company slug."""
        url = f"{self.base_url}/{company_slug}?mode=json"
        logger.debug("Fetching Lever postings", company=company_slug, url=url)
        
        try:
            async with httpx.AsyncClient(timeout=settings.lever_timeout) as client:
                response = await client.get(url)
                if response.status_code == 404:
                    logger.warning("Lever company slug not found", company=company_slug)
                    return []
                response.raise_for_status()
                data = response.json()
                
            logger.debug("Fetched Lever postings", company=company_slug, count=len(data))
            
            jobs = []
            query_lower = query.lower()
            loc_lower = location.lower()
            
            for item in data:
                title = item.get("text", "")
                
                categories = item.get("categories", {})
                loc_name = categories.get("location", "")
                commitment = categories.get("commitment", "")  # e.g., "Full-time" or "Contract"
                
                # Check query and location relevance locally since public endpoint returns all active jobs
                matches_query = not query or query_lower in title.lower() or query_lower in company_slug
                matches_location = not location or loc_lower in loc_name.lower() or loc_lower == "remote" and "remote" in loc_name.lower()
                
                if not (matches_query and matches_location):
                    continue
                    
                external_id = f"{company_slug}_{item.get('id')}"
                company = company_slug.replace("-", " ").title()
                
                # Lever provides plaintext description in 'additionalPlainText' or rich in description HTML
                desc_text = item.get("additionalPlainText", "")
                if not desc_text:
                    # Fallback description parts
                    desc_text = f"{title} position at {company} in {loc_name}."
                    
                apply_url = item.get("hostedUrl")
                posted_ts = item.get("createdAt")
                posted_at = self.parse_date(posted_ts)
                
                # Work mode heuristics
                work_mode = "onsite"
                loc_name_lower = loc_name.lower()
                if "remote" in loc_name_lower or "work from home" in loc_name_lower:
                    work_mode = "remote"
                elif "hybrid" in loc_name_lower:
                    work_mode = "hybrid"
                    
                # Employment type
                emp_type = commitment.lower()
                if "full-time" in emp_type or "fulltime" in emp_type:
                    emp_type = "full-time"
                elif "contract" in emp_type:
                    emp_type = "contract"
                elif "part-time" in emp_type or "parttime" in emp_type:
                    emp_type = "part-time"
                elif "intern" in emp_type:
                    emp_type = "internship"
                else:
                    emp_type = None

                # Extract basic skills from description/title
                required_skills = []
                for skill in ["Python", "Java", "React", "Docker", "Kubernetes", "AWS", "CAD", "PLM", "Rulestream"]:
                    if skill.lower() in title.lower() or skill.lower() in desc_text.lower():
                        required_skills.append(skill)

                job = Job(
                    source_id=source_id,
                    external_id=external_id,
                    title=title,
                    company=company,
                    location=loc_name,
                    work_mode=work_mode,
                    employment_type=emp_type,
                    description=desc_text,
                    description_summary=desc_text[:300] + "..." if len(desc_text) > 300 else desc_text,
                    required_skills=required_skills,
                    apply_url=apply_url,
                    posted_at=posted_at,
                    is_active=True,
                    raw_data=item
                )
                jobs.append(job)
                
                if len(jobs) >= limit:
                    break
                    
            return jobs
        except Exception as e:
            logger.error("Failed to fetch Lever postings", company=company_slug, error=str(e))
            return []

    async def get_details(self, external_id: str) -> Optional[Dict[str, Any]]:
        """Lever public API returns full details in search, so details are pre-loaded."""
        return None

    def health_check(self) -> bool:
        """Lever is a public service; always returns True."""
        return True
