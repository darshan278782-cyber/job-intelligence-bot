"""
Search history model.

Stores search queries and results for analytics and re-execution.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.postgres import Base


class SearchHistory(Base):
    """Record of a job search query and its results."""

    __tablename__ = "search_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    query: Mapped[str] = mapped_column(String(1000), nullable=False)
    filters: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    # Filters example:
    # {"location": "San Francisco", "work_mode": "remote", "salary_min": 100000}

    sources_used: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    results_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    top_match_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    execution_time_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(
        String(20), default="completed", nullable=False
    )  # pending, running, completed, failed
    error_message: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    searched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    user = relationship("User", back_populates="search_history")

    def __repr__(self) -> str:
        return (
            f"<SearchHistory(id={self.id}, query='{self.query[:50]}', "
            f"results={self.results_count})>"
        )
