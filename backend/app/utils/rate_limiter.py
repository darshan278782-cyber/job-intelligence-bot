"""
Rate limiter using Redis sliding window algorithm.

Provides:
- Token bucket rate limiting per client IP
- Configurable limits per endpoint
- FastAPI dependency injection
"""

from __future__ import annotations

import logging
import time
from typing import Optional

from app.config.settings import settings
from app.database.redis import get_redis

logger = logging.getLogger(__name__)


class RateLimiter:
    """
    Redis-based sliding window rate limiter.

    Uses sorted sets with timestamps as scores for accurate
    sliding window rate limiting.
    """

    def __init__(
        self,
        requests_per_minute: int = 60,
        burst: int = 10,
        prefix: str = "ratelimit",
    ):
        self.requests_per_minute = requests_per_minute
        self.burst = burst
        self.prefix = prefix
        self.window_seconds = 60

    async def is_allowed(self, identifier: str) -> tuple[bool, dict]:
        """
        Check if a request is allowed under the rate limit.

        Args:
            identifier: Unique client identifier (e.g., IP address).

        Returns:
            Tuple of (is_allowed, rate_limit_info)
        """
        try:
            redis = await get_redis()
            key = f"{self.prefix}:{identifier}"
            now = time.time()
            window_start = now - self.window_seconds

            pipeline = redis.pipeline()

            # Remove expired entries
            pipeline.zremrangebyscore(key, 0, window_start)

            # Count current requests in window
            pipeline.zcard(key)

            # Add current request
            pipeline.zadd(key, {str(now): now})

            # Set TTL on the key
            pipeline.expire(key, self.window_seconds + 1)

            results = await pipeline.execute()
            current_count = results[1]

            remaining = max(0, self.requests_per_minute - current_count)
            is_allowed = current_count < self.requests_per_minute + self.burst

            info = {
                "limit": self.requests_per_minute,
                "remaining": remaining,
                "reset": int(now + self.window_seconds),
                "retry_after": 0 if is_allowed else int(self.window_seconds - (now - window_start)),
            }

            if not is_allowed:
                logger.warning(
                    f"Rate limit exceeded for {identifier}: "
                    f"{current_count}/{self.requests_per_minute} requests"
                )
                # Remove the request we just added since it's being rejected
                await redis.zrem(key, str(now))

            return is_allowed, info

        except Exception as e:
            # If Redis is down, allow the request (fail-open)
            logger.error(f"Rate limiter error: {e}")
            return True, {
                "limit": self.requests_per_minute,
                "remaining": -1,
                "reset": 0,
                "retry_after": 0,
            }

    async def reset(self, identifier: str) -> None:
        """Reset rate limit for a specific identifier."""
        try:
            redis = await get_redis()
            key = f"{self.prefix}:{identifier}"
            await redis.delete(key)
        except Exception as e:
            logger.error(f"Rate limiter reset error: {e}")


# ─── Pre-configured Limiters ─────────────────────────

# General API rate limiter
api_limiter = RateLimiter(
    requests_per_minute=settings.rate_limit_requests_per_minute,
    burst=settings.rate_limit_burst,
    prefix="ratelimit:api",
)

# Upload rate limiter (stricter)
upload_limiter = RateLimiter(
    requests_per_minute=5,
    burst=2,
    prefix="ratelimit:upload",
)

# AI feature rate limiter (most restrictive due to cost)
ai_limiter = RateLimiter(
    requests_per_minute=20,
    burst=5,
    prefix="ratelimit:ai",
)

# Job search rate limiter
search_limiter = RateLimiter(
    requests_per_minute=30,
    burst=5,
    prefix="ratelimit:search",
)
