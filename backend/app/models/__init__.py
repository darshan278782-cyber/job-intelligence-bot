"""
Models package — SQLAlchemy ORM models.

All models are imported here so that:
1. Alembic can detect them for autogenerate migrations
2. SQLAlchemy registers them with Base.metadata
3. Relationship back_populates work correctly
"""

from app.models.user import User
from app.models.resume import Resume
from app.models.candidate_profile import CandidateProfile
from app.models.skill import Skill
from app.models.project import Project
from app.models.education import Education
from app.models.experience import Experience
from app.models.job_source import JobSource
from app.models.job import Job
from app.models.job_match import JobMatch
from app.models.saved_job import SavedJob
from app.models.alert import Alert
from app.models.search_history import SearchHistory

__all__ = [
    "User",
    "Resume",
    "CandidateProfile",
    "Skill",
    "Project",
    "Education",
    "Experience",
    "JobSource",
    "Job",
    "JobMatch",
    "SavedJob",
    "Alert",
    "SearchHistory",
]
