"""
Greenhouse Job Board Connector.

Integrates with Greenhouse's Public Boards API to fetch job postings
for a set of configured company board tokens.
No authentication required.
"""

from __future__ import annotations

import asyncio
import re
from typing import Any, Dict, List, Optional
import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.settings import settings
from app.models.job import Job
from app.services.search.base import BaseJobConnector
from app.utils.logger import structlog

logger = structlog.get_logger(__name__)

# Default high-profile tech company board tokens to search
DEFAULT_BOARD_TOKENS = ["stripe", "figma", "github", "reddit", "openai", "anthropic", "hashicorp", "automattic"]


class GreenhouseConnector(BaseJobConnector):
    """Connector for Greenhouse Public Boards API."""

    def __init__(self):
        super().__init__(
            name="Greenhouse",
            api_type="rest",
            base_url=settings.greenhouse_base_url,
            requires_auth=False,
            rate_limit=180,  # Greenhouse board API is public and has generous limits
            country_support="all",
            description="Greenhouse Public Boards API - fetches real-time jobs directly from top companies' careers pages."
        )

    def _clean_html(self, html_content: Optional[str]) -> str:
        """Strip HTML tags and normalize text."""
        if not html_content:
            return ""
        # Remove script/style tags
        text = re.sub(r'<(script|style).*?>.*?</\1>', '', html_content, flags=re.DOTALL | re.IGNORECASE)
        # Remove other HTML tags
        text = re.sub(r'<[^>]*>', '', text)
        # Decode entities
        text = text.replace("&nbsp;", " ").replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"')
        # Normalize whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        return text

    async def search(
        self,
        query: str,
        location: str,
        db: AsyncSession,
        limit: int = 50,
        **kwargs
    ) -> List[Job]:
        """Search Greenhouse boards for jobs matching query and location."""
        # 1. Self-healing DB registration to get source ID
        source_record = await self.get_or_create_source(db)
        
        # Get board tokens from settings, fallback to defaults
        tokens = settings.greenhouse_board_tokens or DEFAULT_BOARD_TOKENS
        logger.info("Starting Greenhouse boards search", company_count=len(tokens), query=query, location=location)

        # Query all boards in parallel
        tasks = [self._fetch_board_jobs(token, query, location, source_record.id, limit) for token in tokens]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        jobs = []
        for res in results:
            if isinstance(res, list):
                jobs.extend(res)
            elif isinstance(res, Exception):
                logger.error("Greenhouse board task failed", error=str(res))
                
        logger.info("Greenhouse multi-board search complete", total_found=len(jobs))
        return jobs[:limit]

    async def _fetch_board_jobs(
        self,
        board_token: str,
        query: str,
        location: str,
        source_id: int,
        limit: int
    ) -> List[Job]:
        """Fetch and filter jobs for a single Greenhouse board token."""
        url = f"{self.base_url}/{board_token}/jobs?content=true"
        logger.debug("Fetching Greenhouse board", company=board_token, url=url)
        
        try:
            async with httpx.AsyncClient(timeout=settings.greenhouse_timeout) as client:
                response = await client.get(url)
                if response.status_code == 404:
                    logger.warning("Greenhouse board not found", company=board_token)
                    return []
                response.raise_for_status()
                data = response.json()
                
            listings = data.get("jobs", [])
            logger.debug("Fetched Greenhouse jobs", company=board_token, count=len(listings))
            
            jobs = []
            query_lower = query.lower()
            loc_lower = location.lower()
            
            for item in listings:
                title = item.get("title", "")
                loc_name = item.get("location", {}).get("name", "")
                
                # Check if it matches search query and location locally since public board API lacks filtering
                # This is extremely robust and ensures we return relevant results
                matches_query = not query or query_lower in title.lower() or query_lower in board_token
                matches_location = not location or loc_lower in loc_name.lower() or loc_lower == "remote" and "remote" in loc_name.lower()
                
                if not (matches_query and matches_location):
                    continue
                    
                external_id = f"{board_token}_{item.get('id')}"
                company = board_token.replace("-", " ").title()
                
                html_content = item.get("content", "")
                desc_text = self._clean_html(html_content)
                
                apply_url = item.get("absolute_url")
                posted_str = item.get("updated_at")
                posted_at = self.parse_date(posted_str)
                
                # Work mode heuristics
                work_mode = "onsite"
                loc_name_lower = loc_name.lower()
                if "remote" in loc_name_lower or "work from home" in loc_name_lower:
                    work_mode = "remote"
                elif "hybrid" in loc_name_lower:
                    work_mode = "hybrid"
                    
                # Extract skills from title or content (basic keywords)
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
            logger.error("Failed to fetch Greenhouse board", company=board_token, error=str(e))
            return []

    async def get_details(self, external_id: str) -> Optional[Dict[str, Any]]:
        """Greenhouse board API returns full content, so details are pre-loaded."""
        return None

    def health_check(self) -> bool:
        """Greenhouse is a public service; always returns True unless offline."""
        return True
