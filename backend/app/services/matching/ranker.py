"""
Job Ranking Service.

Coordinates batch matching calculations for candidate profiles, manages persistence
of match records, and ranks results by compatibility.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from sqlalchemy import select, delete
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.candidate_profile import CandidateProfile
from app.models.job import Job
from app.models.job_match import JobMatch
from app.services.matching.engine import get_match_engine
from app.utils.logger import structlog

logger = structlog.get_logger(__name__)


class JobRanker:
    """Coordinates batch job matching, database persistence, and sorting."""

    def __init__(self):
        self.engine = get_match_engine()

    async def rank_jobs_for_profile(
        self,
        profile_id: int,
        db: AsyncSession,
        job_ids: Optional[List[int]] = None,
        limit: int = 100
    ) -> List[JobMatch]:
        """
        Calculate match scores for a profile against jobs and persist them.
        
        Args:
            profile_id: The ID of the CandidateProfile
            db: Async database session
            job_ids: Optional list of specific job IDs to match.
                     If None, matches all active jobs that do not have a match record yet.
            limit: Maximum number of matches to return
            
        Returns:
            List of JobMatch ORM models sorted by total_score descending.
        """
        logger.info("Starting job ranking for profile", profile_id=profile_id)

        # 1. Fetch profile with preloaded relationships to avoid lazy-loading issues
        stmt = (
            select(CandidateProfile)
            .where(CandidateProfile.id == profile_id)
            .options(
                selectinload(CandidateProfile.skills),
                selectinload(CandidateProfile.experience)
            )
        )
        result = await db.execute(stmt)
        profile = result.scalar_one_or_none()
        
        if not profile:
            raise ValueError(f"CandidateProfile with ID {profile_id} not found")

        # 2. Query for jobs to match
        if job_ids:
            # Match specific jobs
            jobs_stmt = select(Job).where(Job.id.in_(job_ids), Job.is_active == True)
        else:
            # Match all active jobs that do not have a JobMatch entry for this profile yet
            subquery = (
                select(JobMatch.job_id)
                .where(JobMatch.profile_id == profile_id)
            )
            jobs_stmt = (
                select(Job)
                .where(Job.is_active == True)
                .where(Job.id.not_in(subquery))
            )

        jobs_res = await db.execute(jobs_stmt)
        jobs_to_match = jobs_res.scalars().all()
        
        logger.info("Found jobs needing match calculations", count=len(jobs_to_match))
        
        if not jobs_to_match:
            # If no new jobs, just return existing matches sorted by score
            logger.info("No new jobs to match. Returning existing matches.")
            existing_stmt = (
                select(JobMatch)
                .where(JobMatch.profile_id == profile_id)
                .options(selectinload(JobMatch.job).selectinload(Job.source))
                .order_by(JobMatch.total_score.desc())
                .limit(limit)
            )
            existing_res = await db.execute(existing_stmt)
            return list(existing_res.scalars().all())

        # 3. Calculate match scores
        new_matches: List[JobMatch] = []
        for job in jobs_to_match:
            try:
                # Preload source to avoid lazy load in schema serialization
                if not job.source:
                    await db.refresh(job, ["source"])
                
                match = await self.engine.calculate_match_score(profile, job)
                new_matches.append(match)
            except Exception as e:
                logger.error(
                    "Failed to calculate match score for job",
                    profile_id=profile_id,
                    job_id=job.id,
                    error=str(e)
                )
                continue

        # 4. Clear any existing matches for the targeted jobs (just in case) to avoid duplicates
        if new_matches:
            target_job_ids = [m.job_id for m in new_matches]
            try:
                await db.execute(
                    delete(JobMatch)
                    .where(JobMatch.profile_id == profile_id)
                    .where(JobMatch.job_id.in_(target_job_ids))
                )
                await db.commit()
            except Exception as e:
                logger.warning("Failed to clean up pre-existing matches, continuing", error=str(e))
                await db.rollback()

            # 5. Bulk save new match records
            try:
                db.add_all(new_matches)
                await db.commit()
                logger.info("Successfully calculated and persisted new matches", count=len(new_matches))
            except Exception as e:
                logger.error("Failed to save new job matches to database", error=str(e))
                await db.rollback()
                raise

        # 6. Retrieve and return sorted matches
        final_stmt = (
            select(JobMatch)
            .where(JobMatch.profile_id == profile_id)
            .options(selectinload(JobMatch.job).selectinload(Job.source))
            .order_by(JobMatch.total_score.desc())
            .limit(limit)
        )
        final_res = await db.execute(final_stmt)
        sorted_matches = final_res.scalars().all()
        
        return list(sorted_matches)


# Global singleton instance
_job_ranker = None

def get_job_ranker() -> JobRanker:
    """Get or create the global JobRanker singleton."""
    global _job_ranker
    if _job_ranker is None:
        _job_ranker = JobRanker()
    return _job_ranker
