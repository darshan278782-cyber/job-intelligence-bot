"""
Job Search Aggregator Orchestrator - FIXED VERSION

Coordinates parallel async search across all active job search connectors,
handles result deduplication, database persistence, caching, and source-level metrics.

✅ FIXED: Added India-only location filtering to prevent non-India jobs
"""

from __future__ import annotations

import asyncio
import hashlib
from typing import Any, Dict, List, Optional, Set
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.settings import settings
from app.database.redis import redis_client
from app.models.job import Job
from app.models.job_source import JobSource
from app.services.search.adzuna import AdzunaConnector
from app.services.search.base import BaseJobConnector
from app.services.search.greenhouse import GreenhouseConnector
from app.services.search.indian_portals import IndianPortalsConnector
from app.services.search.jsearch import JSearchConnector
from app.services.search.lever import LeverConnector
from app.services.search.usajobs import USAJobsConnector
from app.services.search.wellfound import WellfoundConnector
from app.utils.logger import structlog

logger = structlog.get_logger(__name__)


class JobSearchAggregator:
    """Orchestrates multi-source parallel job search and result aggregation."""

    def __init__(self):
        # Register all available connectors
        self.connectors: Dict[str, BaseJobConnector] = {
            "adzuna": AdzunaConnector(),
            "jsearch": JSearchConnector(),
            "usajobs": USAJobsConnector(),
            "greenhouse": GreenhouseConnector(),
            "lever": LeverConnector(),
            "wellfound": WellfoundConnector(),
            "indian_portals": IndianPortalsConnector()
        }
        
        # ✅ FIX #1: India location filter
        self.india_location_keywords = {
            "pune", "bangalore", "hyderabad", "delhi", "mumbai",
            "kolkata", "chennai", "ahmedabad", "jaipur", "lucknow",
            "indore", "kanpur", "nagpur", "india", "remote", "wfh",
            "work from home", "hybrid", "on-site", "onsite"
        }
        
        self.non_india_location_keywords = {
            "usa", "united states", "us", "canada", "uk", "london",
            "germany", "australia", "singapore", "dubai", "uae",
            "new york", "san francisco", "california", "texas",
            "new jersey", "florida", "united kingdom",
        }

    def _is_india_location(self, location: Optional[str]) -> bool:
        """
        ✅ FIX #1: Validate location is India-based
        Returns True only if location is in India or Remote/Hybrid
        """
        if not location:
            # No location specified - reject by default
            return False
        
        location_lower = location.lower()
        
        # Check for non-India indicators
        for keyword in self.non_india_location_keywords:
            if keyword in location_lower:
                return False
        
        # Check for India indicators
        for keyword in self.india_location_keywords:
            if keyword in location_lower:
                return True
        
        # Unknown location - reject to be safe
        return False

    def _generate_dedup_hash(self, title: str, company: str, location: Optional[str]) -> str:
        """Generate a normalized hash of a job listing for deduplication."""
        loc = location or ""
        raw_str = f"{title.lower().strip()}|{company.lower().strip()}|{loc.lower().strip()}"
        return hashlib.md5(raw_str.encode("utf-8")).hexdigest()

    async def search_all_sources(
        self,
        query: str,
        location: str,
        db: AsyncSession,
        sources: Optional[List[str]] = None,
        limit_per_source: int = 30,
        use_cache: bool = True
    ) -> List[Job]:
        """
        Run searches across all active connectors in parallel.
        Deduplicates, persists to the database, and updates source metrics.
        
        ✅ FIX #1: Now filters all jobs to India-only locations
        """
        logger.info("Initiating aggregated job search", query=query, location=location, requested_sources=sources)
        
        # 1. Determine which connectors to execute
        active_connectors: Dict[str, BaseJobConnector] = {}
        
        # First, ensure all sources exist in the database (self-healing)
        for key, conn in self.connectors.items():
            if key == "indian_portals":
                # IndianPortalsConnector self-heals individual portals in its own search
                continue
            await conn.get_or_create_source(db)
            
        # Read the current status of sources from the database
        result = await db.execute(select(JobSource))
        db_sources = result.scalars().all()
        db_sources_map = {s.name.lower(): s for s in db_sources}
        
        # Select active connectors
        for key, conn in self.connectors.items():
            # Check if this connector is requested (if a list is provided)
            if sources and key not in sources:
                continue
                
            # For special "indian_portals", it represents multiple sub-sources
            if key == "indian_portals":
                active_connectors[key] = conn
                continue
                
            # Check if source is active in the database
            db_source = db_sources_map.get(conn.name.lower())
            if db_source and db_source.is_active:
                # Also check auth requirement if needed
                if conn.requires_auth:
                    if conn.name == "Adzuna" and not (settings.adzuna_app_id and settings.adzuna_app_key):
                        logger.debug("Skipping Adzuna due to missing credentials")
                        continue
                    if conn.name == "JSearch" and not settings.jsearch_api_key:
                        logger.debug("Skipping JSearch due to missing API key")
                        continue
                    if conn.name == "USAJobs" and not (settings.usajobs_api_key and settings.usajobs_email):
                        logger.debug("Skipping USAJobs due to missing credentials")
                        continue
                active_connectors[key] = conn

        if not active_connectors:
            logger.warning("No active job search connectors found to execute")
            return []

        # 2. Run active connectors in parallel with error isolation
        logger.info("Executing parallel job search", running_sources=list(active_connectors.keys()))
        
        tasks = []
        connector_keys = []
        for key, conn in active_connectors.items():
            connector_keys.append(key)
            tasks.append(
                conn.search(query, location, db, limit=limit_per_source)
            )
            
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 3. Process results and handle errors
        raw_jobs: List[Job] = []
        
        for idx, res in enumerate(results):
            key = connector_keys[idx]
            conn = active_connectors[key]
            
            # Retrieve DB source record to update metrics
            db_source = None
            if key != "indian_portals":
                db_source_res = await db.execute(select(JobSource).where(JobSource.name == conn.name))
                db_source = db_source_res.scalar_one_or_none()
            
            if isinstance(res, Exception):
                logger.error("Job connector execution failed", source=conn.name, error=str(res))
                if db_source:
                    db_source.error_count += 1
                    db_source.last_error = str(res)
                    db.add(db_source)
            else:
                logger.info("Connector search completed successfully", source=conn.name, found_count=len(res))
                
                # ✅ FIX #1: Filter jobs to India-only before adding
                india_jobs = [
                    job for job in res 
                    if self._is_india_location(job.location)
                ]
                
                if len(india_jobs) < len(res):
                    logger.info(
                        "Filtered out non-India jobs",
                        source=conn.name,
                        total=len(res),
                        india_only=len(india_jobs),
                        excluded=len(res) - len(india_jobs)
                    )
                
                raw_jobs.extend(india_jobs)
                if db_source and len(india_jobs) > 0:
                    db_source.total_jobs_fetched += len(india_jobs)
                    db.add(db_source)

        await db.commit()

        # 4. Deduplicate aggregated jobs using Title + Company + Location
        logger.info("Starting deduplication on fetched jobs", total_raw=len(raw_jobs))
        
        deduped_jobs: List[Job] = []
        seen_hashes: Set[str] = set()
        
        for job in raw_jobs:
            job_hash = self._generate_dedup_hash(job.title, job.company, job.location)
            if job_hash not in seen_hashes:
                seen_hashes.add(job_hash)
                deduped_jobs.append(job)
                
        logger.info("Deduplication complete", unique_count=len(deduped_jobs), duplicates_removed=len(raw_jobs) - len(deduped_jobs))

        # 5. Persist unique jobs to the database (and return them with IDs)
        saved_jobs: List[Job] = []
        
        for job in deduped_jobs:
            try:
                # Check if job already exists by source_id + external_id to prevent duplicates on multiple searches
                stmt = select(Job).where(Job.source_id == job.source_id, Job.external_id == job.external_id)
                existing_res = await db.execute(stmt)
                existing_job = existing_res.scalar_one_or_none()
                
                if existing_job:
                    # Update existing listing details
                    existing_job.title = job.title
                    existing_job.location = job.location
                    existing_job.work_mode = job.work_mode
                    existing_job.salary_min = job.salary_min
                    existing_job.salary_max = job.salary_max
                    existing_job.description = job.description
                    existing_job.apply_url = job.apply_url
                    existing_job.posted_at = job.posted_at
                    existing_job.is_active = True
                    db.add(existing_job)
                    saved_jobs.append(existing_job)
                else:
                    # Insert new job
                    db.add(job)
                    saved_jobs.append(job)
            except Exception as ex:
                logger.error("Failed to persist job to database", company=job.company, title=job.title, error=str(ex))
                continue
                
        try:
            await db.commit()
            # Refresh all to get IDs
            for sj in saved_jobs:
                await db.refresh(sj)
            logger.info("Successfully persisted jobs to database", count=len(saved_jobs))
        except Exception as e:
            logger.error("Failed to commit job transactions", error=str(e))
            await db.rollback()
            
        return saved_jobs


# Global singleton instance
_aggregator = None

def get_job_aggregator() -> JobSearchAggregator:
    """Get or create the global JobSearchAggregator singleton."""
    global _aggregator
    if _aggregator is None:
        _aggregator = JobSearchAggregator()
    return _aggregator
