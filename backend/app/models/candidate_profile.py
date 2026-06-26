"""
Candidate profile model.

Stores the structured profile extracted from a resume.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.postgres import Base


class CandidateProfile(Base):
    """Structured candidate profile extracted from resume."""

    __tablename__ = "candidate_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    resume_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("resumes.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )

    # Personal information
    name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    linkedin_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    github_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    portfolio_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    location: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # Professional information
    current_title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    total_experience_years: Mapped[float | None] = mapped_column(Float, nullable=True)
    salary_expectation: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # Aggregated data (for quick access without joining)
    all_skills: Mapped[list | None] = mapped_column(JSONB, nullable=True)  # List of skill names
    all_titles: Mapped[list | None] = mapped_column(JSONB, nullable=True)  # All job titles held
    keywords: Mapped[list | None] = mapped_column(JSONB, nullable=True)  # Extracted keywords
    domains: Mapped[list | None] = mapped_column(JSONB, nullable=True)  # Industry domains
    tools: Mapped[list | None] = mapped_column(JSONB, nullable=True)  # Tools & technologies
    certifications: Mapped[list | None] = mapped_column(JSONB, nullable=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    resume = relationship("Resume", back_populates="candidate_profile")
    skills = relationship("Skill", back_populates="profile", cascade="all, delete-orphan")
    projects = relationship("Project", back_populates="profile", cascade="all, delete-orphan")
    education = relationship("Education", back_populates="profile", cascade="all, delete-orphan")
    experience = relationship("Experience", back_populates="profile", cascade="all, delete-orphan")
    job_matches = relationship("JobMatch", back_populates="profile", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<CandidateProfile(id={self.id}, name='{self.name}', title='{self.current_title}')>"
