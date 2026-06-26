"""
Indian Job Portals Connector.

Handles registration and smart search redirect URL generation for major Indian
job portals: Cutshort, Instahyre, Foundit (Monster India), and Hirist.
Provides a legally compliant, highly functional integration for Indian candidates.
"""

from __future__ import annotations

import urllib.parse
from typing import Any, Dict, List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.job import Job
from app.models.job_source import JobSource
from app.services.search.base import BaseJobConnector
from app.utils.logger import structlog

logger = structlog.get_logger(__name__)

PORTALS_CONFIG = {
    "Cutshort": {
        "base_url": "https://cutshort.io",
        "search_url": "https://cutshort.io/jobs?q={query}&l={location}",
        "description": "Cutshort - AI-powered recruitment platform for premium tech talent in India."
    },
    "Instahyre": {
        "base_url": "https://www.instahyre.com",
        "search_url": "https://www.instahyre.com/search-jobs?skills={query}&location={location}",
        "description": "Instahyre - Premium curated jobs platform connecting top tech professionals with top companies in India."
    },
    "Foundit": {
        "base_url": "https://www.foundit.in",
        "search_url": "https://www.foundit.in/search/jobs?keyword={query}&location={location}",
        "description": "Foundit (formerly Monster India) - one of India's largest job networks with millions of active listings."
    },
    "Hirist": {
        "base_url": "https://www.hirist.com",
        "search_url": "https://www.hirist.com/search.html?keyword={query}",
        "description": "Hirist - India's premier job board exclusively for high-end technology roles."
    }
}


class IndianPortalsConnector(BaseJobConnector):
    """Orchestrator and connector for Indian tech job boards."""

    def __init__(self):
        # We initialize with a generic name, but we will register individual sources in search()
        super().__init__(
            name="Indian Portals",
            api_type="redirect",
            base_url="https://cutshort.io",
            requires_auth=False,
            description="Aggregated redirect search cards for Cutshort, Instahyre, Foundit, and Hirist."
        )

    async def get_or_create_portal_source(self, name: str, db: AsyncSession) -> JobSource:
        """Helper to register each portal as a separate JobSource."""
        config = PORTALS_CONFIG[name]
        try:
            result = await db.execute(select(JobSource).where(JobSource.name == name))
            source = result.scalar_one_or_none()

            if not source:
                logger.info("Registering Indian portal job source", source=name)
                source = JobSource(
                    name=name,
                    api_type="redirect",
                    base_url=config["base_url"],
                    is_active=True,
                    requires_auth=False,
                    country_support="in",
                    description=config["description"]
                )
                db.add(source)
                await db.commit()
                await db.refresh(source)
            return source
        except Exception as e:
            logger.error("Failed to register Indian portal source", source=name, error=str(e))
            await db.rollback()
            raise

    async def search(
        self,
        query: str,
        location: str,
        db: AsyncSession,
        limit: int = 5,
        **kwargs
    ) -> List[Job]:
        """Generate search redirect cards for all active Indian portals."""
        logger.info("Generating Indian portals redirect search cards", query=query, location=location)
        
        jobs = []
        q_encoded = urllib.parse.quote_plus(query)
        l_encoded = urllib.parse.quote_plus(location or "")
        
        for name, config in PORTALS_CONFIG.items():
            try:
                # 1. Register the portal as a separate JobSource dynamically
                source_record = await self.get_or_create_portal_source(name, db)
                
                # Check if this source is active in the database
                if not source_record.is_active:
                    continue
                
                # 2. Build redirect URL
                if name == "Hirist":
                    # Hirist search doesn't take location parameter easily in URL
                    redirect_url = config["search_url"].format(query=q_encoded)
                else:
                    redirect_url = config["search_url"].format(query=q_encoded, location=l_encoded)
                
                # 3. Create high-fidelity portal card
                desc = (
                    f"Click below to explore real-time {query} jobs on {name}. "
                    f"{config['description']} Access their extensive database of premium tech roles, "
                    "product companies, and high-growth startups in India."
                )
                
                job = Job(
                    source_id=source_record.id,
                    external_id=f"{name.lower()}_{urllib.parse.quote_plus(query)}_{urllib.parse.quote_plus(location or '')}",
                    title=f"Search {query} Opportunities on {name}",
                    company=name,
                    location=location or "India / Remote",
                    work_mode="remote" if "remote" in (location or "").lower() else "hybrid",
                    description=desc,
                    description_summary=f"Explore matching {query} positions directly on {name}.",
                    required_skills=[s.strip() for s in query.split() if len(s) > 2],
                    apply_url=redirect_url,
                    is_active=True,
                    raw_data={"redirect_url": redirect_url, "query": query, "location": location}
                )
                jobs.append(job)
            except Exception as e:
                logger.error("Failed to generate redirect card for portal", portal=name, error=str(e))
                continue
                
        return jobs

    async def get_details(self, external_id: str) -> Optional[Dict[str, Any]]:
        return None

    def health_check(self) -> bool:
        return True
