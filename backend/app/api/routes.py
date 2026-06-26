"""
API router aggregation.

Combines all API endpoint routers under the /api prefix.
"""

from __future__ import annotations

from fastapi import APIRouter

from app.api.health import router as health_router
from app.api.resume import router as resume_router
from app.api.jobs import router as jobs_router
from app.api.ai_features import router as ai_features_router
from app.api.exports import router as exports_router

# ─── Main API Router ─────────────────────────────────
api_router = APIRouter(prefix="/api")

# ─── Include Sub-Routers ─────────────────────────────
api_router.include_router(health_router, tags=["Health"])
api_router.include_router(resume_router, tags=["Resume"])
api_router.include_router(jobs_router, tags=["Jobs"])
api_router.include_router(ai_features_router, tags=["AI Features"])
api_router.include_router(exports_router, tags=["Exports"])

# Routers added in later phases:
# api_router.include_router(ai_features_router, tags=["AI Features"])
# api_router.include_router(exports_router, tags=["Exports"])
