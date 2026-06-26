"""
Resume Pydantic schemas.

Request/response models for resume upload and parsing endpoints.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.schemas.common import BaseSchema


class ResumeUploadResponse(BaseSchema):
    """Response after uploading a resume."""

    id: int
    filename: str
    file_type: str
    file_size: int
    parsing_status: str
    uploaded_at: datetime
    message: str = "Resume uploaded successfully. Processing started."


class ResumeStatusResponse(BaseSchema):
    """Response for resume processing status check."""

    id: int
    filename: str
    parsing_status: str
    parsing_error: Optional[str] = None
    processed_at: Optional[datetime] = None


class ParsedResumeData(BaseModel):
    """Structured data extracted from a resume."""

    # Personal
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    portfolio_url: Optional[str] = None
    location: Optional[str] = None

    # Professional
    current_title: Optional[str] = None
    summary: Optional[str] = None
    total_experience_years: Optional[float] = None
    salary_expectation: Optional[str] = None

    # Lists
    skills: List[str] = Field(default_factory=list)
    past_titles: List[str] = Field(default_factory=list)
    tools: List[str] = Field(default_factory=list)
    technologies: List[str] = Field(default_factory=list)
    keywords: List[str] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)
    domains: List[str] = Field(default_factory=list)

    # Structured sections
    experience: List[Dict[str, Any]] = Field(default_factory=list)
    education: List[Dict[str, Any]] = Field(default_factory=list)
    projects: List[Dict[str, Any]] = Field(default_factory=list)


class ResumeDetailResponse(BaseSchema):
    """Full resume detail with parsed data."""

    id: int
    filename: str
    file_type: str
    file_size: int
    parsing_status: str
    uploaded_at: datetime
    processed_at: Optional[datetime] = None
    parsed_data: Optional[ParsedResumeData] = None
