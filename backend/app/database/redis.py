"""
Redis connection and cache utilities.

Provides:
- Async Redis client with connection pooling
- Cache get/set/delete with TTL
- JSON serialization for complex objects
- Health check
"""

from __future__ import annotations

import json
import logging
from typing import Any, Optional

import redis.asyncio as aioredis

from app.config.settings import settings

logger = logging.getLogger(__name__)

# ─── Redis Client ────────────────────────────────────
redis_client: Optional[aioredis.Redis] = None


async def init_redis() -> aioredis.Redis:
    """Initialize Redis connection pool."""
    global redis_client
    logger.info("Initializing Redis connection...")
    try:
        redis_client = aioredis.from_url(
            settings.effective_redis_url,
            encoding="utf-8",
            decode_responses=True,
            max_connections=20,
            socket_timeout=5,
            socket_connect_timeout=5,
            retry_on_timeout=True,
        )
        # Verify connection
        await redis_client.ping()
        logger.info(
            "Redis connection established",
            extra={"host": settings.redis_host, "port": settings.redis_port},
        )
        return redis_client
    except Exception as e:
        logger.error(f"Failed to connect to Redis: {e}")
        raise


async def get_redis() -> aioredis.Redis:
    """Get Redis client instance. Initialize if needed."""
    global redis_client
    if redis_client is None:
        await init_redis()
    return redis_client


async def close_redis() -> None:
    """Close Redis connection."""
    global redis_client
    if redis_client:
        logger.info("Closing Redis connection...")
        await redis_client.close()
        redis_client = None
        logger.info("Redis connection closed.")


# ─── Cache Utilities ─────────────────────────────────

async def cache_get(key: str) -> Optional[Any]:
    """
    Get value from cache. Returns None if key doesn't exist.
    Automatically deserializes JSON values.
    """
    try:
        client = await get_redis()
        value = await client.get(key)
        if value is None:
            return None
        try:
            return json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return value
    except Exception as e:
        logger.warning(f"Cache get failed for key '{key}': {e}")
        return None


async def cache_set(
    key: str,
    value: Any,
    ttl: Optional[int] = None,
) -> bool:
    """
    Set value in cache with optional TTL (seconds).
    Automatically serializes complex objects to JSON.
    """
    try:
        client = await get_redis()
        if isinstance(value, (dict, list)):
            value = json.dumps(value, default=str)
        expire = ttl or settings.redis_cache_ttl
        await client.set(key, value, ex=expire)
        return True
    except Exception as e:
        logger.warning(f"Cache set failed for key '{key}': {e}")
        return False


async def cache_delete(key: str) -> bool:
    """Delete a key from cache."""
    try:
        client = await get_redis()
        await client.delete(key)
        return True
    except Exception as e:
        logger.warning(f"Cache delete failed for key '{key}': {e}")
        return False


async def cache_exists(key: str) -> bool:
    """Check if a key exists in cache."""
    try:
        client = await get_redis()
        return bool(await client.exists(key))
    except Exception as e:
        logger.warning(f"Cache exists check failed for key '{key}': {e}")
        return False


async def cache_set_hash(key: str, mapping: dict, ttl: Optional[int] = None) -> bool:
    """Set a hash in Redis."""
    try:
        client = await get_redis()
        serialized = {k: json.dumps(v, default=str) if isinstance(v, (dict, list)) else str(v) for k, v in mapping.items()}
        await client.hset(key, mapping=serialized)
        if ttl:
            await client.expire(key, ttl)
        return True
    except Exception as e:
        logger.warning(f"Cache hash set failed for key '{key}': {e}")
        return False


async def cache_get_hash(key: str) -> Optional[dict]:
    """Get a hash from Redis."""
    try:
        client = await get_redis()
        result = await client.hgetall(key)
        if not result:
            return None
        deserialized = {}
        for k, v in result.items():
            try:
                deserialized[k] = json.loads(v)
            except (json.JSONDecodeError, TypeError):
                deserialized[k] = v
        return deserialized
    except Exception as e:
        logger.warning(f"Cache hash get failed for key '{key}': {e}")
        return None


async def cache_increment(key: str, amount: int = 1) -> Optional[int]:
    """Increment a counter in Redis."""
    try:
        client = await get_redis()
        return await client.incrby(key, amount)
    except Exception as e:
        logger.warning(f"Cache increment failed for key '{key}': {e}")
        return None


async def check_redis_health() -> dict:
    """Check Redis health and return status."""
    try:
        client = await get_redis()
        await client.ping()
        info = await client.info("memory")
        return {
            "status": "healthy",
            "redis": "connected",
            "used_memory": info.get("used_memory_human", "unknown"),
        }
    except Exception as e:
        logger.error(f"Redis health check failed: {e}")
        return {"status": "unhealthy", "redis": str(e)}
