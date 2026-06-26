"""
Abstract Base Job Connector.

Defines the interface and common utilities for all external job search API integrations.
Includes self-healing database registration for each job source.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.job import Job
from app.models.job_source import JobSource
from app.utils.logger import structlog
from app.utils.retry import retry

logger = structlog.get_logger(__name__)


class BaseJobConnector(ABC):
    """Abstract base class for all job board search connectors."""

    def __init__(
        self,
        name: str,
        api_type: str,
        base_url: str,
        requires_auth: bool = False,
        rate_limit: Optional[int] = None,
        country_support: Optional[str] = None,
        description: Optional[str] = None
    ):
        self.name = name
        self.api_type = api_type
        self.base_url = base_url
        self.requires_auth = requires_auth
        self.rate_limit = rate_limit
        self.country_support = country_support
        self.description = description

    async def get_or_create_source(self, db: AsyncSession) -> JobSource:
        """
        Get or create the JobSource DB record for this connector (self-healing registration).
        """
        try:
            result = await db.execute(select(JobSource).where(JobSource.name == self.name))
            source = result.scalar_one_or_none()

            if not source:
                logger.info("Registering new job source in database", source=self.name)
                source = JobSource(
                    name=self.name,
                    api_type=self.api_type,
                    base_url=self.base_url,
                    is_active=True,
                    rate_limit=self.rate_limit,
                    requires_auth=self.requires_auth,
                    country_support=self.country_support,
                    description=self.description
                )
                db.add(source)
                await db.commit()
                await db.refresh(source)
            return source
        except Exception as e:
            logger.error("Failed to get or create job source in database", source=self.name, error=str(e))
            await db.rollback()
            raise

    @abstractmethod
    async def search(
        self,
        query: str,
        location: str,
        db: AsyncSession,
        limit: int = 50,
        **kwargs
    ) -> List[Job]:
        """
        Search external job board and return a list of uncommitted Job ORM models.
        
        Args:
            query: The search term (e.g., 'Python Engineer')
            location: The search location (e.g., 'San Francisco, CA')
            db: Async database session for logging and self-healing registry
            limit: Maximum number of results to return
            **kwargs: Extra filter arguments
            
        Returns:
            List of Job instances with source_id populated.
        """
        pass

    @abstractmethod
    async def get_details(self, external_id: str) -> Optional[Dict[str, Any]]:
        """Fetch full details/description of a job if needed."""
        pass

    @abstractmethod
    def health_check(self) -> bool:
        """Verify that the API endpoint is reachable."""
        pass

    # ─── Utility Helpers For Connectors ──────────────────

    def parse_salary(
        self,
        min_val: Any,
        max_val: Any,
        currency: Optional[str] = "USD",
        period: Optional[str] = "yearly"
    ) -> tuple[Optional[float], Optional[float], Optional[str], Optional[str]]:
        """Clean and normalize salary ranges."""
        try:
            parsed_min = float(min_val) if min_val is not None else None
            parsed_max = float(max_val) if max_val is not None else None
            return parsed_min, parsed_max, currency, period
        except (ValueError, TypeError):
            return None, None, currency, period

    def parse_date(self, date_str: Optional[str]) -> Optional[datetime]:
        """Parse ISO, epoch, or common date strings into timezone-aware datetime."""
        if not date_str:
            return None
            
        # If already datetime
        if isinstance(date_str, datetime):
            return date_str if date_str.tzinfo else date_str.replace(tzinfo=timezone.utc)
            
        try:
            # Handle epoch timestamp (int or float)
            if isinstance(date_str, (int, float)) or (isinstance(date_str, str) and date_str.isdigit()):
                return datetime.fromtimestamp(float(date_str), timezone.utc)
                
            # Try parsing ISO 8601
            dt = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
            return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
        except Exception:
            # Fallback patterns
            for fmt in ("%Y-%m-%d", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%a, %d %b %Y %H:%M:%S %Z"):
                try:
                    dt = datetime.strptime(date_str, fmt)
                    return dt.replace(tzinfo=timezone.utc)
                except ValueError:
                    continue
            logger.debug("Failed to parse date string, returning None", date_str=date_str)
            return None
