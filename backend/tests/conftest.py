"""
Pytest configuration and fixtures.

Provides:
- Async test client for FastAPI
- Database session fixtures (SQLite in-memory override)
- Redis mock fixtures (in-memory mock Redis client with pipeline support)
"""

from __future__ import annotations

import asyncio
from typing import AsyncGenerator, Generator
from unittest.mock import patch

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.dialects.postgresql import JSONB, ARRAY

from app.main import app
from app.database.postgres import Base, get_db
from app.models import *  # Registers all models with Base.metadata


# ─── Custom Dialect Compilation Rules for SQLite ──────────
# These rules allow PostgreSQL-specific types like JSONB and ARRAY
# to be compiled into SQLite-compatible types during test execution.

@compiles(JSONB, "sqlite")
def compile_jsonb_sqlite(element, compiler, **kw):
    """Compile PostgreSQL JSONB as JSON in SQLite."""
    return "JSON"

@compiles(ARRAY, "sqlite")
def compile_array_sqlite(element, compiler, **kw):
    """Compile PostgreSQL ARRAY as JSON in SQLite."""
    return "JSON"


# ─── Mock Redis Implementation ──────────────────────────

class MockPipeline:
    """Mock implementation of a Redis pipeline for rate limiting support."""
    def __init__(self, mock_redis):
        self.mock_redis = mock_redis
        self.commands = []

    def incrby(self, name, amount=1):
        self.commands.append(("incrby", name, amount))
        return self

    def expire(self, name, time):
        self.commands.append(("expire", name, time))
        return self

    async def execute(self):
        results = []
        for cmd in self.commands:
            if cmd[0] == "incrby":
                results.append(await self.mock_redis.incrby(cmd[1], cmd[2]))
            elif cmd[0] == "expire":
                results.append(True)
        return results


class MockRedis:
    """Mock implementation of the Redis client for unit testing."""
    def __init__(self, *args, **kwargs):
        self.store = {}

    def pipeline(self, transaction=True):
        return MockPipeline(self)

    async def ping(self):
        return True

    async def info(self, section=None):
        return {"used_memory_human": "0B"}

    async def get(self, key):
        return self.store.get(key)

    async def set(self, key, value, ex=None, px=None, nx=False, xx=False, keepttl=False):
        self.store[key] = str(value)
        return True

    async def delete(self, *keys):
        count = 0
        for key in keys:
            if key in self.store:
                del self.store[key]
                count += 1
        return count

    async def exists(self, *keys):
        count = 0
        for key in keys:
            if key in self.store:
                count += 1
        return count

    async def hset(self, name, key=None, value=None, mapping=None, items=None):
        if mapping:
            for k, v in mapping.items():
                self.store[f"{name}:{k}"] = str(v)
        elif key is not None:
            self.store[f"{name}:{key}"] = str(value)
        return 1

    async def hgetall(self, name):
        result = {}
        prefix = f"{name}:"
        for k, v in self.store.items():
            if k.startswith(prefix):
                sub_key = k[len(prefix):]
                result[sub_key] = v
        return result

    async def incrby(self, name, amount=1):
        val = int(self.store.get(name, 0)) + amount
        self.store[name] = str(val)
        return val

    async def close(self):
        pass


# ─── Database Fixtures and Overrides ───────────────────

# In-memory SQLite database for async testing
async_test_engine = create_async_engine(
    "sqlite+aiosqlite:///:memory:",
    echo=False,
    connect_args={"check_same_thread": False}  # Needed for SQLite in multi-thread/async contexts
)

async_test_session_factory = async_sessionmaker(
    bind=async_test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency override for get_db that uses the SQLite in-memory database."""
    async with async_test_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()

# Register the dependency override on the FastAPI app
app.dependency_overrides[get_db] = override_get_db


@pytest_asyncio.fixture(scope="session", autouse=True)
async def setup_test_db() -> AsyncGenerator[None, None]:
    """
    Session-scoped fixture to set up and tear down the in-memory SQLite database.
    Creates all tables before running tests and drops them after all tests complete.
    """
    async with async_test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        
    yield
    
    async with async_test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await async_test_engine.dispose()


@pytest.fixture(scope="session", autouse=True)
def mock_redis_globally() -> Generator[MockRedis, None, None]:
    """
    Session-scoped fixture that globally mocks the Redis client connection.
    Prevents tests from trying to connect to a live Redis server.
    """
    mock_client = MockRedis()
    
    with patch("app.database.redis.redis_client", mock_client), \
         patch("app.database.redis.init_redis", return_value=mock_client), \
         patch("app.database.redis.get_redis", return_value=mock_client):
        yield mock_client


# ─── General Fixtures ─────────────────────────────────

@pytest.fixture(scope="session")
def event_loop():
    """Create an event loop for the test session."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    """Async HTTP test client for FastAPI application."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.fixture
def sample_resume_text() -> str:
    """Sample resume text for testing."""
    return """
    John Doe
    Software Engineer
    john.doe@example.com | +1-555-123-4567
    linkedin.com/in/johndoe | github.com/johndoe
    San Francisco, CA

    EXPERIENCE
    Senior Software Engineer at TechCorp (2020 - Present)
    - Built microservices using Python, FastAPI, and Docker
    - Led a team of 5 engineers
    - Implemented CI/CD pipelines using GitHub Actions

    Software Engineer at StartupXYZ (2017 - 2020)
    - Developed web applications using React, TypeScript, and Node.js
    - Managed PostgreSQL and Redis databases
    - Integrated REST APIs and GraphQL endpoints

    EDUCATION
    B.S. Computer Science, Stanford University (2013 - 2017)
    GPA: 3.8/4.0

    SKILLS
    Python, JavaScript, TypeScript, React, FastAPI, Django,
    Docker, Kubernetes, AWS, PostgreSQL, Redis, MongoDB,
    Git, CI/CD, Agile, Machine Learning

    CERTIFICATIONS
    AWS Solutions Architect Associate
    Google Cloud Professional Cloud Architect

    PROJECTS
    Job Intelligence Bot - AI-powered job search tool
    Open Source Contributor - Various Python libraries
    """
