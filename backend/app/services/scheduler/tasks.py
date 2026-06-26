"""
Celery tasks for background scheduler.

Bridges Celery autodiscovery with APScheduler job definitions.
"""

from __future__ import annotations

import asyncio

from app.celery_app import celery
from app.services.scheduler.jobs import daily_email_alerts_job, daily_job_search_job


@celery.task(name="app.services.scheduler.jobs.daily_job_search")
def daily_job_search():
    """Celery task to run the daily job search and matching pipeline."""
    asyncio.run(daily_job_search_job())


@celery.task(name="app.services.scheduler.jobs.daily_email_alerts")
def daily_email_alerts():
    """Celery task to dispatch daily email alerts to candidates."""
    asyncio.run(daily_email_alerts_job())
