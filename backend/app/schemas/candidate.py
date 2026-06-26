"""
Candidate Pydantic schemas.

Request/response models for candidate profile endpoints.
"""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import Field

from app.schemas.common import BaseSchema


class SkillSchema(BaseSchema):
    """Skill detail."""

    id: Optional[int] = None
    name: str
    category: Optional[str] = None
    proficiency_level: Optional[str] = None
    confidence_score: Optional[float] = None
    is_inferred: bool = False
    source: Optional[str] = None


class ProjectSchema(BaseSchema):
    """Project detail."""

    id: Optional[int] = None
    name: str
    description: Optional[str] = None
    technologies: List[str] = Field(default_factory=list)
    url: Optional[str] = None
    role: Optional[str] = None


class EducationSchema(BaseSchema):
    """Education detail."""

    id: Optional[int] = None
    institution: str
    degree: Optional[str] = None
    field_of_study: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    gpa: Optional[float] = None


class ExperienceSchema(BaseSchema):
    """Experience detail."""

    id: Optional[int] = None
    company: str
    title: str
    location: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    is_current: bool = False
    description: Optional[str] = None
    responsibilities: List[str] = Field(default_factory=list)
    technologies_used: List[str] = Field(default_factory=list)


class CandidateProfileResponse(BaseSchema):
    """Full candidate profile response."""

    id: int
    resume_id: int
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    portfolio_url: Optional[str] = None
    location: Optional[str] = None
    current_title: Optional[str] = None
    summary: Optional[str] = None
    total_experience_years: Optional[float] = None
    salary_expectation: Optional[str] = None

    # Related data
    skills: List[SkillSchema] = Field(default_factory=list)
    projects: List[ProjectSchema] = Field(default_factory=list)
    education: List[EducationSchema] = Field(default_factory=list)
    experience: List[ExperienceSchema] = Field(default_factory=list)

    # Aggregated
    all_skills: List[str] = Field(default_factory=list)
    all_titles: List[str] = Field(default_factory=list)
    keywords: List[str] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)

    created_at: Optional[datetime] = None
