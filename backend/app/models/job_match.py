"""
Job match model.

Stores match scores between candidate profiles and job listings.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.postgres import Base


class JobMatch(Base):
    """Match score between a candidate profile and a job listing."""

    __tablename__ = "job_matches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    profile_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("candidate_profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    job_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("jobs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Component scores (0.0 - 1.0, before weighting)
    skills_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    experience_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    title_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    domain_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    salary_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    location_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    # Weighted total score (0 - 100)
    total_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False, index=True)

    # Classification based on total score
    classification: Mapped[str] = mapped_column(
        String(20), default="partial", nullable=False
    )  # excellent, strong, good, partial

    # Skill details
    matched_skills: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    missing_skills: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    bonus_skills: Mapped[list | None] = mapped_column(JSONB, nullable=True)

    # Score breakdown explanation
    score_breakdown: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    calculated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    profile = relationship("CandidateProfile", back_populates="job_matches")
    job = relationship("Job", back_populates="matches")

    def __repr__(self) -> str:
        return (
            f"<JobMatch(id={self.id}, profile_id={self.profile_id}, "
            f"job_id={self.job_id}, score={self.total_score:.1f}%, "
            f"classification='{self.classification}')>"
        )

    @staticmethod
    def classify_score(score: float) -> str:
        """Classify a match score into a tier."""
        if score >= 95:
            return "excellent"
        elif score >= 85:
            return "strong"
        elif score >= 70:
            return "good"
        elif score >= 50:
            return "partial"
        return "low"
