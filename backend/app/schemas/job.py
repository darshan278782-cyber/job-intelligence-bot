"""
Job and Match Pydantic schemas.

Request/response models for job search, matching, and results endpoints.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.schemas.common import BaseSchema


# ─── Job Search Request ──────────────────────────────

class JobSearchRequest(BaseModel):
    """Request to trigger a multi-source job search."""

    profile_id: int = Field(..., description="Candidate profile ID to search against")
    keywords: Optional[List[str]] = Field(default=None, description="Additional search keywords")
    location: Optional[str] = Field(default=None, description="Preferred location")
    work_mode: Optional[str] = Field(default=None, description="remote, onsite, hybrid")
    salary_min: Optional[float] = Field(default=None, description="Minimum salary")
    salary_max: Optional[float] = Field(default=None, description="Maximum salary")
    experience_level: Optional[str] = Field(default=None, description="entry, mid, senior, lead")
    sources: Optional[List[str]] = Field(
        default=None, description="Specific sources to search (default: all active)"
    )
    max_results: Optional[int] = Field(default=100, ge=1, le=500, description="Max results total")


class MatchCalculateRequest(BaseModel):
    """Request to calculate match scores."""

    profile_id: int
    job_ids: Optional[List[int]] = Field(
        default=None, description="Specific job IDs (default: all unmatched)"
    )


# ─── Job Response ────────────────────────────────────

class JobResponse(BaseSchema):
    """Individual job listing response."""

    id: int
    title: str
    company: str
    location: Optional[str] = None
    work_mode: Optional[str] = None
    salary_min: Optional[float] = None
    salary_max: Optional[float] = None
    salary_currency: Optional[str] = None
    salary_display: Optional[str] = None
    experience_required: Optional[str] = None
    employment_type: Optional[str] = None
    seniority_level: Optional[str] = None
    description_summary: Optional[str] = None
    required_skills: List[str] = Field(default_factory=list)
    apply_url: Optional[str] = None
    company_logo: Optional[str] = None
    posted_at: Optional[datetime] = None
    source_name: Optional[str] = None
    is_active: bool = True


# ─── Match Response ──────────────────────────────────

class JobMatchResponse(BaseSchema):
    """Job match result with scores."""

    id: int
    job: JobResponse
    total_score: float
    classification: str  # excellent, strong, good, partial

    # Component scores (0-100)
    skills_score: float
    experience_score: float
    title_score: float
    domain_score: float
    salary_score: float
    location_score: float

    # Skill details
    matched_skills: List[str] = Field(default_factory=list)
    missing_skills: List[str] = Field(default_factory=list)
    bonus_skills: List[str] = Field(default_factory=list)

    calculated_at: Optional[datetime] = None


class JobMatchListResponse(BaseModel):
    """Paginated list of job matches."""

    success: bool = True
    total: int
    page: int
    page_size: int
    total_pages: int
    matches: List[JobMatchResponse]
    stats: Optional[Dict[str, Any]] = None


# ─── Saved Job ───────────────────────────────────────

class SaveJobRequest(BaseModel):
    """Request to save/bookmark a job."""

    job_id: int
    notes: Optional[str] = None


class SavedJobResponse(BaseSchema):
    """Saved job response."""

    id: int
    job: JobResponse
    notes: Optional[str] = None
    status: str
    saved_at: datetime
    applied_at: Optional[datetime] = None


# ─── Search History ──────────────────────────────────

class SearchHistoryResponse(BaseSchema):
    """Search history entry."""

    id: int
    query: str
    filters: Optional[Dict[str, Any]] = None
    sources_used: List[str] = Field(default_factory=list)
    results_count: int
    execution_time_ms: Optional[int] = None
    status: str
    searched_at: datetime
