"""
Alert model.

Stores user alert configurations for job notifications.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.postgres import Base


class Alert(Base):
    """User alert configuration for job notifications."""

    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    alert_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # high_match, remote_jobs, new_jobs, daily_digest, custom
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    config: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    # Config examples:
    # {"min_match_score": 85, "keywords": ["python", "fastapi"]}
    # {"work_mode": "remote", "locations": ["US", "UK"]}
    # {"sources": ["adzuna", "jsearch"], "max_results": 10}

    delivery_method: Mapped[str] = mapped_column(
        String(20), default="email", nullable=False
    )  # email, webhook
    frequency: Mapped[str] = mapped_column(
        String(20), default="daily", nullable=False
    )  # daily, weekly, immediate
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_triggered: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    trigger_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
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
    user = relationship("User", back_populates="alerts")

    def __repr__(self) -> str:
        status = "active" if self.is_active else "inactive"
        return f"<Alert(id={self.id}, type='{self.alert_type}', status='{status}')>"
