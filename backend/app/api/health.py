"""
Health check endpoint.

Provides system health status including:
- Application status
- Database connectivity
- Redis connectivity
- ChromaDB connectivity
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from fastapi import APIRouter

from app.config.settings import settings
from app.database.postgres import check_db_health
from app.database.redis import check_redis_health
from app.database.chromadb import check_chromadb_health

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/health", summary="Health Check", response_model=None)
async def health_check():
    """
    System health check endpoint.

    Returns the status of all dependent services:
    - PostgreSQL database
    - Redis cache
    - ChromaDB vector database
    """
    db_health = await check_db_health()
    redis_health = await check_redis_health()

    try:
        chromadb_health = check_chromadb_health()
    except Exception as e:
        chromadb_health = {"status": "unhealthy", "chromadb": str(e)}

    # Overall status is unhealthy if any dependency is down
    all_healthy = all(
        h.get("status") == "healthy"
        for h in [db_health, redis_health, chromadb_health]
    )

    return {
        "status": "healthy" if all_healthy else "degraded",
        "application": {
            "name": settings.app_name,
            "version": "1.0.0",
            "environment": settings.app_env,
        },
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "services": {
            "database": db_health,
            "redis": redis_health,
            "chromadb": chromadb_health,
        },
    }


@router.get("/health/ready", summary="Readiness Check", response_model=None)
async def readiness_check():
    """
    Kubernetes-style readiness probe.

    Returns 200 only if all services are ready.
    Returns 503 if any dependency is unavailable.
    """
    db_health = await check_db_health()
    redis_health = await check_redis_health()

    all_ready = all(
        h.get("status") == "healthy"
        for h in [db_health, redis_health]
    )

    if not all_ready:
        from fastapi.responses import JSONResponse
        return JSONResponse(
            status_code=503,
            content={
                "status": "not_ready",
                "services": {
                    "database": db_health,
                    "redis": redis_health,
                },
            },
        )

    return {"status": "ready"}


@router.get("/health/live", summary="Liveness Check", response_model=None)
async def liveness_check():
    """
    Kubernetes-style liveness probe.

    Simple check that the application process is running.
    """
    return {"status": "alive"}
