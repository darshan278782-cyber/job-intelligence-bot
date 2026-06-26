"""
Wellfound (formerly AngelList Talent) Job Board Connector.

Provides smart URL generation and redirection for startup jobs.
Since Wellfound's API is restricted to enterprise clients, this connector
generates exact real-time search redirect links and creates high-fidelity
portal listings in the dashboard, enabling legal, compliant, and seamless integration.
"""

from __future__ import annotations

import urllib.parse
from typing import Any, Dict, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.job import Job
from app.services.search.base import BaseJobConnector
from app.utils.logger import structlog

logger = structlog.get_logger(__name__)


class WellfoundConnector(BaseJobConnector):
    """Connector for Wellfound startup jobs."""

    def __init__(self):
        super().__init__(
            name="Wellfound",
            api_type="redirect",
            base_url="https://wellfound.com",
            requires_auth=False,
            description="Wellfound (formerly AngelList) - the world's leading platform for startup and tech jobs."
        )

    def generate_redirect_url(self, query: str, location: str) -> str:
        """Generate the exact search result URL on Wellfound."""
        # Clean query and location
        q_encoded = urllib.parse.quote_plus(query)
        l_encoded = urllib.parse.quote_plus(location)
        
        # Wellfound search URL structure
        # Example: https://wellfound.com/jobs?q=software+engineer&l=san+francisco
        return f"https://wellfound.com/jobs?q={q_encoded}&l={l_encoded}"

    async def search(
        self,
        query: str,
        location: str,
        db: AsyncSession,
        limit: int = 5,
        **kwargs
    ) -> List[Job]:
        """Generate high-fidelity portal job items that redirect to Wellfound search results."""
        # 1. Self-healing DB registration to get source ID
        source_record = await self.get_or_create_source(db)
        
        logger.info("Generating Wellfound redirect search cards", query=query, location=location)
        
        redirect_url = self.generate_redirect_url(query, location)
        
        # Generate a beautiful, dynamic card informing the user they can search real-time startup listings
        job = Job(
            source_id=source_record.id,
            external_id=f"wellfound_{urllib.parse.quote_plus(query)}_{urllib.parse.quote_plus(location)}",
            title=f"Explore {query} Roles at Startups",
            company="Wellfound (AngelList)",
            location=location or "Remote / Worldwide",
            work_mode="remote" if "remote" in location.lower() else "hybrid",
            description=(
                f"Click below to explore real-time {query} job listings at top startups on Wellfound. "
                "Wellfound hosts thousands of active, highly-funded tech startup jobs with transparent salary "
                "and equity ranges. Find early-stage to growth-stage startup opportunities matching your profile."
            ),
            description_summary="Search thousands of active tech startup listings on Wellfound with transparent salary and equity.",
            required_skills=[s.strip() for s in query.split() if len(s) > 2],
            apply_url=redirect_url,
            is_active=True,
            raw_data={"redirect_url": redirect_url, "query": query, "location": location}
        )
        
        return [job]

    async def get_details(self, external_id: str) -> Optional[Dict[str, Any]]:
        """Redirect connectors do not support direct detail fetching."""
        return None

    def health_check(self) -> bool:
        """Always healthy since it relies on browser redirection."""
        return True
