"""
Match-specific Pydantic schemas.

Models for ATS scoring, skill gap, and AI feature responses.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# ─── ATS Score ───────────────────────────────────────

class ATSScoreResponse(BaseModel):
    """ATS compatibility score response."""

    overall_score: float = Field(..., description="0-100 ATS score")
    grade: str  # A+, A, B, C, D, F
    keyword_density_score: float
    format_score: float
    section_completeness_score: float
    matched_keywords: List[str] = Field(default_factory=list)
    missing_keywords: List[str] = Field(default_factory=list)
    suggestions: List[str] = Field(default_factory=list)
    detailed_breakdown: Optional[Dict[str, Any]] = None


# ─── Skill Gap ───────────────────────────────────────

class SkillGapItem(BaseModel):
    """Individual skill gap detail."""

    skill: str
    status: str  # strong, partial, missing
    importance: str  # required, preferred, nice_to_have
    recommendation: Optional[str] = None
    learning_resources: List[str] = Field(default_factory=list)


class SkillGapResponse(BaseModel):
    """Skill gap analysis response."""

    profile_id: int
    job_id: Optional[int] = None
    strong_skills: List[SkillGapItem] = Field(default_factory=list)
    partial_skills: List[SkillGapItem] = Field(default_factory=list)
    missing_skills: List[SkillGapItem] = Field(default_factory=list)
    overall_readiness: float  # 0-100
    learning_path: List[str] = Field(default_factory=list)
    estimated_time_to_close_gap: Optional[str] = None


# ─── Interview Questions ─────────────────────────────

class InterviewQuestion(BaseModel):
    """Individual interview question."""

    question: str
    category: str  # technical, behavioral, situational, domain
    difficulty: str  # easy, medium, hard
    expected_topics: List[str] = Field(default_factory=list)
    sample_answer_outline: Optional[str] = None


class InterviewQuestionsResponse(BaseModel):
    """Generated interview questions."""

    profile_id: int
    job_id: Optional[int] = None
    role: Optional[str] = None
    questions: List[InterviewQuestion] = Field(default_factory=list)
    preparation_tips: List[str] = Field(default_factory=list)


# ─── Career Advice ───────────────────────────────────

class CareerAdviceResponse(BaseModel):
    """AI-generated career recommendations."""

    profile_id: int
    current_trajectory: Optional[str] = None
    recommended_roles: List[str] = Field(default_factory=list)
    growth_areas: List[str] = Field(default_factory=list)
    industry_trends: List[str] = Field(default_factory=list)
    upskilling_suggestions: List[Dict[str, str]] = Field(default_factory=list)
    salary_insights: Optional[str] = None
    networking_tips: List[str] = Field(default_factory=list)


# ─── Cover Letter ────────────────────────────────────

class CoverLetterRequest(BaseModel):
    """Request to generate a cover letter."""

    profile_id: int
    job_id: int
    tone: str = Field(
        default="professional",
        description="professional, enthusiastic, formal, casual"
    )
    custom_points: Optional[List[str]] = None


class CoverLetterResponse(BaseModel):
    """Generated cover letter."""

    profile_id: int
    job_id: int
    cover_letter: str
    word_count: int
    tone: str
    key_highlights: List[str] = Field(default_factory=list)
