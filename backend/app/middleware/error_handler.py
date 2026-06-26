"""
Global error handling middleware.

Catches all unhandled exceptions and returns structured JSON error responses.
Logs errors with full context for debugging.
"""

from __future__ import annotations

import logging
import traceback

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)


class AppException(Exception):
    """Base application exception with status code and detail."""

    def __init__(
        self,
        status_code: int = 500,
        detail: str = "Internal server error",
        error_code: str = "INTERNAL_ERROR",
        extra: dict | None = None,
    ):
        self.status_code = status_code
        self.detail = detail
        self.error_code = error_code
        self.extra = extra or {}
        super().__init__(detail)


class NotFoundException(AppException):
    """Resource not found."""

    def __init__(self, detail: str = "Resource not found", **kwargs):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=detail,
            error_code="NOT_FOUND",
            **kwargs,
        )


class BadRequestException(AppException):
    """Bad request / validation error."""

    def __init__(self, detail: str = "Bad request", **kwargs):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=detail,
            error_code="BAD_REQUEST",
            **kwargs,
        )


class RateLimitException(AppException):
    """Rate limit exceeded."""

    def __init__(self, detail: str = "Rate limit exceeded", retry_after: int = 60, **kwargs):
        super().__init__(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=detail,
            error_code="RATE_LIMIT_EXCEEDED",
            extra={"retry_after": retry_after},
            **kwargs,
        )


class ExternalServiceException(AppException):
    """External API service error."""

    def __init__(self, service: str, detail: str = "External service error", **kwargs):
        super().__init__(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=detail,
            error_code="EXTERNAL_SERVICE_ERROR",
            extra={"service": service},
            **kwargs,
        )


class FileProcessingException(AppException):
    """File processing error."""

    def __init__(self, detail: str = "File processing error", **kwargs):
        super().__init__(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=detail,
            error_code="FILE_PROCESSING_ERROR",
            **kwargs,
        )


class AIServiceException(AppException):
    """AI service error (OpenAI / Ollama)."""

    def __init__(self, detail: str = "AI service error", provider: str = "unknown", **kwargs):
        super().__init__(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=detail,
            error_code="AI_SERVICE_ERROR",
            extra={"provider": provider},
            **kwargs,
        )


def _build_error_response(
    status_code: int,
    error_code: str,
    detail: str,
    extra: dict | None = None,
) -> JSONResponse:
    """Build a standardized JSON error response."""
    content = {
        "success": False,
        "error": {
            "code": error_code,
            "message": detail,
        },
    }
    if extra:
        content["error"]["details"] = extra

    return JSONResponse(status_code=status_code, content=content)


def setup_error_handlers(app: FastAPI) -> None:
    """Register all error handlers on the FastAPI application."""

    @app.exception_handler(AppException)
    async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
        logger.error(
            f"AppException: {exc.error_code} - {exc.detail}",
            extra={
                "status_code": exc.status_code,
                "error_code": exc.error_code,
                "path": request.url.path,
                "method": request.method,
                "extra": exc.extra,
            },
        )
        response = _build_error_response(
            status_code=exc.status_code,
            error_code=exc.error_code,
            detail=exc.detail,
            extra=exc.extra,
        )
        if isinstance(exc, RateLimitException):
            response.headers["Retry-After"] = str(exc.extra.get("retry_after", 60))
        return response

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        logger.warning(
            f"HTTPException: {exc.status_code} - {exc.detail}",
            extra={"path": request.url.path, "method": request.method},
        )
        return _build_error_response(
            status_code=exc.status_code,
            error_code="HTTP_ERROR",
            detail=str(exc.detail),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        errors = []
        for error in exc.errors():
            field = " -> ".join(str(loc) for loc in error.get("loc", []))
            errors.append({
                "field": field,
                "message": error.get("msg", "Validation error"),
                "type": error.get("type", "value_error"),
            })
        logger.warning(
            "Validation error",
            extra={
                "path": request.url.path,
                "method": request.method,
                "errors": errors,
            },
        )
        return _build_error_response(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            error_code="VALIDATION_ERROR",
            detail="Request validation failed",
            extra={"validation_errors": errors},
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        logger.critical(
            f"Unhandled exception: {type(exc).__name__}: {exc}",
            extra={
                "path": request.url.path,
                "method": request.method,
                "traceback": traceback.format_exc(),
            },
        )
        return _build_error_response(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            error_code="INTERNAL_ERROR",
            detail="An unexpected error occurred. Please try again later.",
        )
