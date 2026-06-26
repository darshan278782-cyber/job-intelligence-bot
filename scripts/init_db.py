"""
Database initialization script.

Usage:
    python scripts/init_db.py

Creates all tables and seeds initial data.
"""

from __future__ import annotations

import asyncio
import logging
import sys
from pathlib import Path

# Add parent to path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.config.settings import settings
from app.database.postgres import Base, engine
from app.utils.logger import setup_logging

logger = logging.getLogger(__name__)


async def init_database():
    """Create all database tables."""
    setup_logging()
    logger.info("Initializing database...")

    try:
        # Import all models to register them with Base
        import app.models  # noqa: F401

        async with engine.begin() as conn:
            logger.info("Creating all tables...")
            await conn.run_sync(Base.metadata.create_all)
            logger.info("All tables created successfully.")

    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        raise
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(init_database())
    print("Database initialized successfully.")
