"""
Background Scheduler Service.

Uses APScheduler to run automated daily job searches, match rankings,
and email alert digests for candidates.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.config.settings import settings
from app.database.postgres import get_db_context
from app.models.candidate_profile import CandidateProfile
from app.models.job import Job
from app.models.job_match import JobMatch
from app.models.alert import Alert
from app.services.search.aggregator import get_job_aggregator
from app.services.search.query_generator import get_query_generator
from app.services.matching.ranker import get_job_ranker
from app.services.alerts.email_alerts import get_email_service
from app.utils.logger import structlog

logger = structlog.get_logger(__name__)


async def daily_job_search_job() -> None:
    """
    Automated background job: searches and matches new jobs for all candidates.
    Runs daily.
    """
    logger.info("Executing scheduled daily job search for all candidates")
    
    async with get_db_context() as db:
        try:
            # 1. Fetch all candidate profiles
            result = await db.execute(
                select(CandidateProfile)
                .options(
                    selectinload(CandidateProfile.skills),
                    selectinload(CandidateProfile.experience)
                )
            )
            profiles = result.scalars().all()
            logger.info("Found candidate profiles for scheduled search", count=len(profiles))
            
            q_gen = get_query_generator()
            aggregator = get_job_aggregator()
            ranker = get_job_ranker()
            
            for profile in profiles:
                try:
                    logger.info("Processing scheduled search for profile", profile_id=profile.id, candidate=profile.name)
                    
                    skills_list = [s.name for s in profile.skills]
                    target_loc = profile.location or "United States"
                    
                    # Generate optimized query matrix
                    queries = await q_gen.generate_optimized_queries(
                        current_title=profile.current_title or "Software Engineer",
                        skills=skills_list,
                        years_of_experience=5.0,
                        target_location=target_loc,
                        use_ai=True
                    )
                    
                    if not queries:
                        continue
                        
                    # Run top 2 queries
                    for q_payload in queries[:2]:
                        logger.debug("Executing scheduled query", query=q_payload["query"], location=q_payload["location"])
                        await aggregator.search_all_sources(
                            query=q_payload["query"],
                            location=q_payload["location"],
                            db=db,
                            limit_per_source=20
                        )
                        
                    # Run ranking and scoring for newly fetched jobs
                    logger.debug("Recalculating match scores", profile_id=profile.id)
                    await ranker.rank_jobs_for_profile(
                        profile_id=profile.id,
                        db=db,
                        limit=100
                    )
                except Exception as pe:
                    logger.error("Failed to process scheduled search for individual profile", profile_id=profile.id, error=str(pe))
                    continue
                    
            logger.info("Scheduled daily job search completed successfully for all profiles")
            
        except Exception as e:
            logger.error("Daily job search scheduled task failed", error=str(e))


async def daily_email_alerts_job() -> None:
    """
    Automated background job: sends email alerts for new high-matching jobs.
    Runs daily.
    """
    logger.info("Executing scheduled daily email alerts dispatcher")
    
    async with get_db_context() as db:
        try:
            # 1. Fetch all active alerts (with preloaded user and profile relationships)
            stmt = (
                select(Alert)
                .where(Alert.is_active == True)
                .options(
                    selectinload(Alert.user).selectinload(User.profiles)  # Fetch user's profiles
                )
            )
            result = await db.execute(stmt)
            alerts = result.scalars().all()
            logger.info("Found active alerts to process", count=len(alerts))
            
            email_service = get_email_service()
            
            for alert in alerts:
                try:
                    user = alert.user
                    if not user or not user.profiles:
                        continue
                        
                    profile = user.profiles[0]  # Get primary profile
                    
                    # Fetch high-matching jobs created/matched in the last 24 hours (or since last_triggered)
                    since_time = alert.last_triggered or (datetime.now(timezone.utc) - timedelta(days=1))
                    
                    match_stmt = (
                        select(JobMatch)
                        .where(JobMatch.profile_id == profile.id)
                        .where(JobMatch.total_score >= 80.0)  # Premium matching threshold
                        .where(JobMatch.created_at >= since_time)
                        .options(selectinload(JobMatch.job).selectinload(Job.source))
                        .order_by(JobMatch.total_score.desc())
                    )
                    
                    match_res = await db.execute(match_stmt)
                    new_high_matches = list(match_res.scalars().all())
                    
                    if new_high_matches:
                        # Send daily digest
                        success = await email_service.send_daily_digest(
                            email=user.email,
                            name=user.name,
                            new_matches=new_high_matches
                        )
                        if success:
                            alert.last_triggered = datetime.now(timezone.utc)
                            db.add(alert)
                except Exception as ae:
                    logger.error("Failed to process alert for alert ID", alert_id=alert.id, error=str(ae))
                    continue
                    
            await db.commit()
            logger.info("Scheduled daily email alerts dispatch completed")
            
        except Exception as e:
            logger.error("Daily email alerts scheduled task failed", error=str(e))


def start_scheduler() -> AsyncIOScheduler:
    """
    Initialize and start the global background scheduler.
    """
    logger.info("Initializing background scheduler", timezone=settings.scheduler_timezone)
    
    scheduler = AsyncIOScheduler(timezone=settings.scheduler_timezone)
    
    # 1. Add daily job search cron
    scheduler.add_job(
        daily_job_search_job,
        trigger=CronTrigger(
            hour=settings.scheduler_daily_search_hour,
            minute=settings.scheduler_daily_search_minute
        ),
        id="daily_job_search",
        name="Daily Job Search & Match Scorer",
        replace_existing=True
    )
    
    # 2. Add daily email digest cron
    scheduler.add_job(
        daily_email_alerts_job,
        trigger=CronTrigger(
            hour=settings.scheduler_daily_alert_hour,
            minute=settings.scheduler_daily_alert_minute
        ),
        id="daily_email_alerts",
        name="Daily Email Alerts Dispatcher",
        replace_existing=True
    )
    
    scheduler.start()
    logger.info("Background scheduler started successfully", jobs=[j.name for j in scheduler.get_jobs()])
    return scheduler


def shutdown_scheduler(scheduler: AsyncIOScheduler) -> None:
    """
    Shut down the background scheduler.
    """
    if scheduler and scheduler.running:
        logger.info("Shutting down background scheduler...")
        scheduler.shutdown(wait=True)
        logger.info("Background scheduler shut down complete.")
