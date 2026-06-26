"""
Rate limiting middleware for FastAPI.

Uses Redis-backed sliding window rate limiter.
Applies per-endpoint rate limits based on client IP.
"""

from __future__ import annotations

import logging

from fastapi import Request, Response, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

from app.utils.rate_limiter import api_limiter, upload_limiter, ai_limiter, search_limiter

logger = logging.getLogger(__name__)

# Map URL prefixes to specific rate limiters
ENDPOINT_LIMITERS = {
    "/api/upload-resume": upload_limiter,
    "/api/ats-score": ai_limiter,
    "/api/skill-gap": ai_limiter,
    "/api/interview-questions": ai_limiter,
    "/api/career-advice": ai_limiter,
    "/api/cover-letter": ai_limiter,
    "/api/search-jobs": search_limiter,
}


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Middleware that applies rate limiting based on client IP.

    Different endpoints get different rate limits:
    - Upload: 5/min
    - AI features: 20/min
    - Job search: 30/min
    - General API: 60/min (default)
    """

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        # Skip rate limiting for health checks and static files
        if request.url.path in ("/api/health", "/health", "/docs", "/redoc", "/openapi.json"):
            return await call_next(request)

        # Only rate limit API endpoints
        if not request.url.path.startswith("/api/"):
            return await call_next(request)

        # Get client identifier (IP address)
        client_ip = request.client.host if request.client else "unknown"
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            client_ip = forwarded_for.split(",")[0].strip()

        # Select appropriate limiter based on endpoint
        limiter = api_limiter  # default
        for prefix, specific_limiter in ENDPOINT_LIMITERS.items():
            if request.url.path.startswith(prefix):
                limiter = specific_limiter
                break

        # Check rate limit
        is_allowed, info = await limiter.is_allowed(client_ip)

        if not is_allowed:
            logger.warning(
                f"Rate limit exceeded for {client_ip} on {request.url.path}",
                extra={"client_ip": client_ip, "path": request.url.path, "info": info},
            )
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "success": False,
                    "error": {
                        "code": "RATE_LIMIT_EXCEEDED",
                        "message": "Too many requests. Please try again later.",
                        "details": {
                            "retry_after": info["retry_after"],
                        },
                    },
                },
                headers={
                    "Retry-After": str(info["retry_after"]),
                    "X-RateLimit-Limit": str(info["limit"]),
                    "X-RateLimit-Remaining": str(info["remaining"]),
                    "X-RateLimit-Reset": str(info["reset"]),
                },
            )

        # Process the request
        response = await call_next(request)

        # Add rate limit headers to response
        response.headers["X-RateLimit-Limit"] = str(info["limit"])
        response.headers["X-RateLimit-Remaining"] = str(info["remaining"])
        response.headers["X-RateLimit-Reset"] = str(info["reset"])

        return response
