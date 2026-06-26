"""
Retry mechanisms with exponential backoff.

Provides:
- Synchronous retry decorator
- Async retry decorator
- Configurable max retries, base delay, exception filtering
- Structured logging of retry attempts
"""

from __future__ import annotations

import asyncio
import functools
import logging
from typing import Any, Callable, Optional, Sequence, Type

from tenacity import (
    RetryError,
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
    before_sleep_log,
    after_log,
)

logger = logging.getLogger(__name__)


def with_retry(
    max_retries: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
    retry_exceptions: Optional[Sequence[Type[Exception]]] = None,
) -> Callable:
    """
    Synchronous retry decorator with exponential backoff.

    Args:
        max_retries: Maximum number of retry attempts.
        base_delay: Initial delay between retries (seconds).
        max_delay: Maximum delay between retries (seconds).
        retry_exceptions: Exception types to retry on. Defaults to all exceptions.

    Usage:
        @with_retry(max_retries=3, base_delay=2.0)
        def call_external_api():
            ...
    """
    exceptions = tuple(retry_exceptions) if retry_exceptions else (Exception,)

    def decorator(func: Callable) -> Callable:
        @retry(
            stop=stop_after_attempt(max_retries + 1),
            wait=wait_exponential(multiplier=base_delay, max=max_delay),
            retry=retry_if_exception_type(exceptions),
            before_sleep=before_sleep_log(logger, logging.WARNING),
            after=after_log(logger, logging.DEBUG),
            reraise=True,
        )
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            return func(*args, **kwargs)

        return wrapper

    return decorator


def async_retry(
    max_retries: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
    retry_exceptions: Optional[Sequence[Type[Exception]]] = None,
) -> Callable:
    """
    Async retry decorator with exponential backoff.

    Args:
        max_retries: Maximum number of retry attempts.
        base_delay: Initial delay between retries (seconds).
        max_delay: Maximum delay between retries (seconds).
        retry_exceptions: Exception types to retry on. Defaults to all exceptions.

    Usage:
        @async_retry(max_retries=3, retry_exceptions=[httpx.HTTPError])
        async def fetch_jobs():
            ...
    """
    exceptions = tuple(retry_exceptions) if retry_exceptions else (Exception,)

    def decorator(func: Callable) -> Callable:
        @retry(
            stop=stop_after_attempt(max_retries + 1),
            wait=wait_exponential(multiplier=base_delay, max=max_delay),
            retry=retry_if_exception_type(exceptions),
            before_sleep=before_sleep_log(logger, logging.WARNING),
            after=after_log(logger, logging.DEBUG),
            reraise=True,
        )
        @functools.wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            return await func(*args, **kwargs)

        return wrapper

    return decorator


def retry_with_fallback(
    primary_func: Callable,
    fallback_func: Callable,
    max_retries: int = 2,
    retry_exceptions: Optional[Sequence[Type[Exception]]] = None,
) -> Callable:
    """
    Try primary function with retries, fall back to alternative on failure.

    Args:
        primary_func: Primary function to call.
        fallback_func: Fallback function if primary fails after retries.
        max_retries: Retries before falling back.
        retry_exceptions: Exception types to catch.

    Usage:
        result = await retry_with_fallback(
            primary_func=call_openai,
            fallback_func=call_ollama,
        )(prompt)
    """
    exceptions = tuple(retry_exceptions) if retry_exceptions else (Exception,)

    def decorator(*args: Any, **kwargs: Any) -> Any:
        retries = 0
        last_error = None

        while retries <= max_retries:
            try:
                return primary_func(*args, **kwargs)
            except exceptions as e:
                last_error = e
                retries += 1
                logger.warning(
                    f"Primary function failed (attempt {retries}/{max_retries + 1}): {e}"
                )

        logger.info(
            f"Falling back after {max_retries + 1} failed attempts. Last error: {last_error}"
        )
        return fallback_func(*args, **kwargs)

    return decorator


async def async_retry_with_fallback(
    primary_func: Callable,
    fallback_func: Callable,
    max_retries: int = 2,
    base_delay: float = 1.0,
    retry_exceptions: Optional[Sequence[Type[Exception]]] = None,
) -> Any:
    """
    Async version: try primary with retries, then fall back.

    Usage:
        result = await async_retry_with_fallback(
            primary_func=lambda p: call_openai(p),
            fallback_func=lambda p: call_ollama(p),
        )
    """
    exceptions = tuple(retry_exceptions) if retry_exceptions else (Exception,)
    last_error = None

    for attempt in range(max_retries + 1):
        try:
            if asyncio.iscoroutinefunction(primary_func):
                return await primary_func()
            return primary_func()
        except exceptions as e:
            last_error = e
            logger.warning(
                f"Primary function failed (attempt {attempt + 1}/{max_retries + 1}): {e}"
            )
            if attempt < max_retries:
                delay = base_delay * (2 ** attempt)
                await asyncio.sleep(delay)

    logger.info(f"Falling back after {max_retries + 1} failed attempts. Last error: {last_error}")
    if asyncio.iscoroutinefunction(fallback_func):
        return await fallback_func()
    return fallback_func()
