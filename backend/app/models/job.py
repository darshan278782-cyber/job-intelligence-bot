"""
Job model.

Stores job listings fetched from various sources.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.postgres import Base


class Job(Base):
    """Job listing from an external source."""

    __tablename__ = "jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("job_sources.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    external_id: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    company: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    location: Mapped[str | None] = mapped_column(String(500), nullable=True)
    work_mode: Mapped[str | None] = mapped_column(
        String(50), nullable=True
    )  # remote, onsite, hybrid
    salary_min: Mapped[float | None] = mapped_column(Float, nullable=True)
    salary_max: Mapped[float | None] = mapped_column(Float, nullable=True)
    salary_currency: Mapped[str | None] = mapped_column(String(10), nullable=True)
    salary_period: Mapped[str | None] = mapped_column(
        String(20), nullable=True
    )  # yearly, monthly, hourly
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    description_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    requirements: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    required_skills: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    experience_required: Mapped[str | None] = mapped_column(String(100), nullable=True)
    education_required: Mapped[str | None] = mapped_column(String(255), nullable=True)
    employment_type: Mapped[str | None] = mapped_column(
        String(50), nullable=True
    )  # full-time, part-time, contract, internship
    seniority_level: Mapped[str | None] = mapped_column(
        String(50), nullable=True
    )  # entry, mid, senior, lead, director
    industry: Mapped[str | None] = mapped_column(String(255), nullable=True)
    apply_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    company_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    company_logo: Mapped[str | None] = mapped_column(String(512), nullable=True)
    posted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)
    raw_data: Mapped[dict | None] = mapped_column(JSONB, nullable=True)  # Original API response
    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    source = relationship("JobSource", back_populates="jobs")
    matches = relationship("JobMatch", back_populates="job", cascade="all, delete-orphan")
    saved_by = relationship("SavedJob", back_populates="job", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Job(id={self.id}, title='{self.title}', company='{self.company}')>"

    @property
    def salary_display(self) -> str:
        """Format salary for display."""
        if self.salary_min and self.salary_max:
            currency = self.salary_currency or "USD"
            return f"{currency} {self.salary_min:,.0f} - {self.salary_max:,.0f}"
        elif self.salary_min:
            currency = self.salary_currency or "USD"
            return f"{currency} {self.salary_min:,.0f}+"
        return "Not specified"
