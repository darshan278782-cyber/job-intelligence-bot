"""
FastAPI Application Entry Point.

Creates and configures the FastAPI application with:
- CORS middleware
- Request logging middleware
- Rate limiting middleware
- Error handlers
- API routers
- Lifespan events (startup/shutdown)
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config.settings import settings
from app.database.postgres import init_db, close_db
from app.database.redis import init_redis, close_redis
from app.middleware.error_handler import setup_error_handlers
from app.middleware.rate_limit import RateLimitMiddleware
from app.middleware.request_logging import RequestLoggingMiddleware
from app.services.scheduler.jobs import start_scheduler, shutdown_scheduler
from app.utils.logger import setup_logging

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager.

    Handles startup and shutdown events:
    - Startup: Initialize logging, database, Redis, scheduler
    - Shutdown: Close connections gracefully
    """
    # ─── Startup ──────────────────────────────────────
    setup_logging()
    logger.info(
        f"Starting {settings.app_name} in {settings.app_env} mode",
        extra={"host": settings.app_host, "port": settings.app_port},
    )

    # Initialize database
    try:
        await init_db()
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        # Don't crash — allow app to start for health check diagnostics
        logger.warning("Application starting without database connection")

    # Initialize Redis
    try:
        await init_redis()
    except Exception as e:
        logger.error(f"Redis initialization failed: {e}")
        logger.warning("Application starting without Redis connection")

    # Initialize and start background scheduler
    scheduler = None
    try:
        scheduler = start_scheduler()
        app.state.scheduler = scheduler
    except Exception as e:
        logger.error(f"Background scheduler initialization failed: {e}")

    logger.info("Application startup complete")
    yield

    # ─── Shutdown ─────────────────────────────────────
    logger.info("Application shutting down...")
    
    # Shut down scheduler
    if scheduler:
        try:
            shutdown_scheduler(scheduler)
        except Exception as e:
            logger.error(f"Failed to shut down scheduler: {e}")
            
    await close_redis()
    await close_db()
    logger.info("Application shutdown complete")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""

    app = FastAPI(
        title="AI Job Intelligence Bot",
        description=(
            "Production-ready AI-powered job search and matching engine. "
            "Upload resumes, search jobs from multiple sources, calculate match scores, "
            "and get AI-generated career insights."
        ),
        version="1.0.0",
        docs_url="/docs" if settings.app_debug else None,
        redoc_url="/redoc" if settings.app_debug else None,
        openapi_url="/openapi.json" if settings.app_debug else None,
        lifespan=lifespan,
    )

    # ─── CORS ─────────────────────────────────────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=[
            "X-Request-ID",
            "X-Response-Time",
            "X-RateLimit-Limit",
            "X-RateLimit-Remaining",
            "X-RateLimit-Reset",
        ],
    )

    # ─── Middleware (order matters: last added = first executed) ─────
    app.add_middleware(RateLimitMiddleware)
    app.add_middleware(RequestLoggingMiddleware)

    # ─── Error Handlers ───────────────────────────────
    setup_error_handlers(app)

    # ─── API Routers ──────────────────────────────────
    from app.api.routes import api_router
    app.include_router(api_router)

    return app


# ─── Application Instance ────────────────────────────
app = create_app()
