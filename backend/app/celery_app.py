"""
Celery application configuration.

Provides:
- Celery app with Redis broker and result backend
- Task autodiscovery
- Retry configuration
- Serialization settings
"""

from __future__ import annotations

import logging

from celery import Celery
from celery.schedules import crontab

from app.config.settings import settings

logger = logging.getLogger(__name__)

# ─── Celery App ──────────────────────────────────────
celery = Celery(
    "job_intelligence_bot",
    broker=settings.effective_celery_broker_url,
    backend=settings.effective_celery_result_backend,
)

# ─── Configuration ───────────────────────────────────
celery.conf.update(
    # Serialization
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",

    # Timezone
    timezone=settings.scheduler_timezone,
    enable_utc=True,

    # Task execution
    task_track_started=True,
    task_time_limit=settings.celery_task_timeout,
    task_soft_time_limit=settings.celery_task_timeout - 30,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,

    # Retry defaults
    task_default_retry_delay=60,
    task_max_retries=settings.celery_max_retries,

    # Result backend
    result_expires=3600,
    result_extended=True,

    # Worker
    worker_max_tasks_per_child=100,
    worker_max_memory_per_child=512000,  # 512 MB

    # Beat schedule (daily job searches and alerts)
    beat_schedule={
        "daily-job-search": {
            "task": "app.services.scheduler.jobs.daily_job_search",
            "schedule": crontab(
                hour=settings.scheduler_daily_search_hour,
                minute=settings.scheduler_daily_search_minute,
            ),
        },
        "daily-email-alerts": {
            "task": "app.services.scheduler.jobs.daily_email_alerts",
            "schedule": crontab(
                hour=settings.scheduler_daily_alert_hour,
                minute=settings.scheduler_daily_alert_minute,
            ),
        },
    },
)

# ─── Auto-discover Tasks ─────────────────────────────
celery.autodiscover_tasks(
    [
        "app.services.resume",
        "app.services.search",
        "app.services.matching",
        "app.services.ai",
        "app.services.alerts",
        "app.services.exports",
        "app.services.scheduler",
    ],
    force=True,
)

logger.info(
    "Celery app configured",
    extra={
        "broker": settings.effective_celery_broker_url,
        "backend": settings.effective_celery_result_backend,
    },
)
