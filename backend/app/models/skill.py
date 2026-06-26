"""
Skill model.

Stores skills extracted from a candidate's resume,
including both explicit and inferred skills.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.postgres import Base


class Skill(Base):
    """Individual skill with category, proficiency, and source."""

    __tablename__ = "skills"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    profile_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("candidate_profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    category: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )  # programming, framework, tool, domain, soft_skill, etc.
    proficiency_level: Mapped[str | None] = mapped_column(
        String(50), nullable=True
    )  # beginner, intermediate, advanced, expert
    confidence_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_inferred: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    source: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )  # resume, inferred, ai_generated
    years_of_use: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    profile = relationship("CandidateProfile", back_populates="skills")

    def __repr__(self) -> str:
        inferred = " (inferred)" if self.is_inferred else ""
        return f"<Skill(id={self.id}, name='{self.name}'{inferred})>"
