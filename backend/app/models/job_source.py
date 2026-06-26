"""
Job source model.

Stores configuration for each job search source/API.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.postgres import Base


class JobSource(Base):
    """Job search source/API configuration."""

    __tablename__ = "job_sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    api_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # rest, graphql, rss, redirect
    base_url: Mapped[str] = mapped_column(String(512), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    rate_limit: Mapped[int | None] = mapped_column(Integer, nullable=True)  # requests per minute
    requires_auth: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    country_support: Mapped[str | None] = mapped_column(String(255), nullable=True)  # CSV of country codes
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)
    last_synced: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    total_jobs_fetched: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_error: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    jobs = relationship("Job", back_populates="source", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        status = "active" if self.is_active else "inactive"
        return f"<JobSource(id={self.id}, name='{self.name}', status='{status}')>"
