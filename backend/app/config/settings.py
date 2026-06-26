"""
Application settings loaded from environment variables.

All configuration is centralized here using Pydantic Settings.
Values are loaded from .env file or environment variables.
No hardcoded values — everything is configurable.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import List, Optional

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ─── Application ──────────────────────────────────
    app_name: str = "job-intelligence-bot"
    app_env: str = "development"
    app_debug: bool = True
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    secret_key: str = "change-this-to-a-random-secret-key-in-production"
    cors_origins: List[str] = ["http://localhost:5173", "http://localhost:3000", "http://localhost:80"]

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        if isinstance(v, str):
            try:
                return json.loads(v)
            except json.JSONDecodeError:
                return [origin.strip() for origin in v.split(",")]
        return v

    # ─── PostgreSQL ───────────────────────────────────
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "job_intelligence"
    postgres_user: str = "job_bot"
    postgres_password: str = "change_this_password"
    database_url: Optional[str] = None
    database_pool_size: int = 20
    database_max_overflow: int = 10
    database_pool_timeout: int = 30

    @property
    def effective_database_url(self) -> str:
        """Build database URL from components if not explicitly set."""
        if self.database_url:
            return self.database_url
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def sync_database_url(self) -> str:
        """Synchronous database URL for Alembic migrations."""
        return self.effective_database_url.replace(
            "postgresql+asyncpg://", "postgresql+psycopg2://"
        )

    # ─── Redis ────────────────────────────────────────
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_db: int = 0
    redis_password: Optional[str] = None
    redis_url: Optional[str] = None
    redis_cache_ttl: int = 3600

    @property
    def effective_redis_url(self) -> str:
        """Build Redis URL from components if not explicitly set."""
        if self.redis_url:
            return self.redis_url
        if self.redis_password:
            return f"redis://:{self.redis_password}@{self.redis_host}:{self.redis_port}/{self.redis_db}"
        return f"redis://{self.redis_host}:{self.redis_port}/{self.redis_db}"

    # ─── ChromaDB ─────────────────────────────────────
    chromadb_host: str = "localhost"
    chromadb_port: int = 8100
    chromadb_collection_prefix: str = "job_bot"

    # ─── Celery ───────────────────────────────────────
    celery_broker_url: Optional[str] = None
    celery_result_backend: Optional[str] = None
    celery_task_timeout: int = 300
    celery_max_retries: int = 3

    @property
    def effective_celery_broker_url(self) -> str:
        if self.celery_broker_url:
            return self.celery_broker_url
        return f"redis://{self.redis_host}:{self.redis_port}/1"

    @property
    def effective_celery_result_backend(self) -> str:
        if self.celery_result_backend:
            return self.celery_result_backend
        return f"redis://{self.redis_host}:{self.redis_port}/2"

    # ─── OpenAI ───────────────────────────────────────
    openai_api_key: Optional[str] = None
    openai_model: str = "gpt-4o-mini"
    openai_max_tokens: int = 4096
    openai_temperature: float = 0.7
    openai_timeout: int = 60

    # ─── Ollama ───────────────────────────────────────
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3:8b"
    ollama_timeout: int = 120

    # ─── Embeddings ───────────────────────────────────
    embedding_model: str = "all-MiniLM-L6-v2"
    embedding_dimension: int = 384

    # ─── Adzuna API ───────────────────────────────────
    adzuna_app_id: Optional[str] = None
    adzuna_app_key: Optional[str] = None
    adzuna_base_url: str = "https://api.adzuna.com/v1/api"
    adzuna_country: str = "us"
    adzuna_results_per_page: int = 50
    adzuna_timeout: int = 30
    adzuna_rate_limit: int = 250

    # ─── JSearch API ──────────────────────────────────
    jsearch_api_key: Optional[str] = None
    jsearch_base_url: str = "https://jsearch.p.rapidapi.com"
    jsearch_host: str = "jsearch.p.rapidapi.com"
    jsearch_results_per_page: int = 20
    jsearch_timeout: int = 30
    jsearch_rate_limit: int = 100

    # ─── USAJobs API ──────────────────────────────────
    usajobs_api_key: Optional[str] = None
    usajobs_email: Optional[str] = None
    usajobs_base_url: str = "https://data.usajobs.gov/api"
    usajobs_results_per_page: int = 250
    usajobs_timeout: int = 30

    # ─── Greenhouse API ───────────────────────────────
    greenhouse_board_tokens: List[str] = []
    greenhouse_base_url: str = "https://boards-api.greenhouse.io/v1/boards"
    greenhouse_timeout: int = 30

    @field_validator("greenhouse_board_tokens", mode="before")
    @classmethod
    def parse_greenhouse_tokens(cls, v):
        if isinstance(v, str):
            return [t.strip() for t in v.split(",") if t.strip()]
        return v

    # ─── Lever API ────────────────────────────────────
    lever_company_slugs: List[str] = []
    lever_base_url: str = "https://api.lever.co/v0/postings"
    lever_timeout: int = 30

    @field_validator("lever_company_slugs", mode="before")
    @classmethod
    def parse_lever_slugs(cls, v):
        if isinstance(v, str):
            return [s.strip() for s in v.split(",") if s.strip()]
        return v

    # ─── Job Search Defaults ─────────────────────────
    job_search_default_radius: int = 50
    job_search_max_results: int = 500
    job_search_cache_ttl: int = 1800
    job_search_concurrent_sources: int = 5

    # ─── Match Engine ────────────────────────────────
    match_skills_weight: float = 0.40
    match_experience_weight: float = 0.25
    match_title_weight: float = 0.15
    match_domain_weight: float = 0.10
    match_salary_weight: float = 0.05
    match_location_weight: float = 0.05
    match_minimum_score: int = 50

    # ─── SMTP ─────────────────────────────────────────
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_use_tls: bool = True
    smtp_user: Optional[str] = None
    smtp_password: Optional[str] = None
    smtp_from_name: str = "Job Intelligence Bot"
    smtp_from_email: Optional[str] = None

    # ─── Scheduler ────────────────────────────────────
    scheduler_daily_search_hour: int = 6
    scheduler_daily_search_minute: int = 0
    scheduler_daily_alert_hour: int = 8
    scheduler_daily_alert_minute: int = 0
    scheduler_timezone: str = "UTC"

    # ─── Rate Limiting ────────────────────────────────
    rate_limit_requests_per_minute: int = 60
    rate_limit_burst: int = 10

    # ─── Logging ──────────────────────────────────────
    log_level: str = "INFO"
    log_format: str = "json"
    log_file: str = "logs/app.log"

    # ─── File Upload ──────────────────────────────────
    upload_max_size_mb: int = 10
    upload_allowed_extensions: List[str] = ["pdf", "docx", "txt"]
    upload_dir: str = "uploads"

    @field_validator("upload_allowed_extensions", mode="before")
    @classmethod
    def parse_upload_extensions(cls, v):
        if isinstance(v, str):
            return [ext.strip() for ext in v.split(",")]
        return v

    # ─── Export ───────────────────────────────────────
    export_dir: str = "exports"
    export_max_rows: int = 10000

    @property
    def upload_path(self) -> Path:
        """Get upload directory as Path object, create if not exists."""
        path = Path(self.upload_dir)
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def export_path(self) -> Path:
        """Get export directory as Path object, create if not exists."""
        path = Path(self.export_dir)
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def log_path(self) -> Path:
        """Get log directory as Path object, create if not exists."""
        path = Path(self.log_file).parent
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def upload_max_size_bytes(self) -> int:
        return self.upload_max_size_mb * 1024 * 1024


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


# Module-level singleton
settings = get_settings()
