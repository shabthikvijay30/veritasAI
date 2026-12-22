"""Reusable asynchronous retry decorator with exponential backoff and timeout support."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from functools import wraps
from typing import ParamSpec, TypeVar

from tenacity import (
    AsyncRetrying,
    RetryCallState,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.core.logging import get_logger

logger = get_logger(__name__)

P = ParamSpec("P")
R = TypeVar("R")

RETRYABLE_HTTP_STATUS_CODES: frozenset[int] = frozenset({429, 500, 502, 503, 504})


def _log_retry_attempt(operation: str) -> Callable[[RetryCallState], None]:
    """Build a tenacity before_sleep callback that emits structured retry logs."""

    def _callback(retry_state: RetryCallState) -> None:
        exc = retry_state.outcome.exception() if retry_state.outcome else None
        delay = retry_state.next_action.sleep if retry_state.next_action else 0.0
        logger.warning(
            "operation_retry",
            operation=operation,
            attempt=retry_state.attempt_number,
            next_delay_seconds=round(delay, 3),
            error_type=type(exc).__name__ if exc else None,
            error=str(exc) if exc else None,
        )

    return _callback


def async_retry(
    *,
    max_retries: int = 3,
    base_delay: float = 0.5,
    max_delay: float = 8.0,
    timeout_seconds: float | None = None,
    retry_exceptions: tuple[type[BaseException], ...] = (Exception,),
    operation_name: str | None = None,
) -> Callable[[Callable[P, Awaitable[R]]], Callable[P, Awaitable[R]]]:
    """Wrap an async function with exponential-backoff retries and optional timeout.

    Args:
        max_retries: Number of retry attempts *after* the initial attempt.
        base_delay: Initial backoff multiplier in seconds.
        max_delay: Maximum backoff delay between attempts in seconds.
        timeout_seconds: Per-attempt timeout enforced via ``asyncio.wait_for``.
        retry_exceptions: Exception classes that should trigger a retry.
        operation_name: Optional label for structured log entries.
    """
    if max_retries < 0:
        raise ValueError("max_retries must be non-negative.")

    def decorator(func: Callable[P, Awaitable[R]]) -> Callable[P, Awaitable[R]]:
        op = operation_name or func.__qualname__
        total_attempts = max_retries + 1

        @wraps(func)
        async def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            retrying = AsyncRetrying(
                stop=stop_after_attempt(total_attempts),
                wait=wait_exponential(multiplier=base_delay, min=base_delay, max=max_delay),
                retry=retry_if_exception_type(retry_exceptions),
                before_sleep=_log_retry_attempt(op),
                reraise=True,
            )

            async for attempt in retrying:
                with attempt:
                    try:
                        if timeout_seconds is not None:
                            return await asyncio.wait_for(
                                func(*args, **kwargs),
                                timeout=timeout_seconds,
                            )
                        return await func(*args, **kwargs)
                    except TimeoutError:
                        logger.warning(
                            "operation_timeout",
                            operation=op,
                            attempt=attempt.retry_state.attempt_number,
                            timeout_seconds=timeout_seconds,
                        )
                        raise

            raise RuntimeError(f"Retry loop exited unexpectedly for {op}.")

        return wrapper

    return decorator


async def execute_with_retry(
    func: Callable[[], Awaitable[R]],
    *,
    max_retries: int = 3,
    base_delay: float = 0.5,
    max_delay: float = 8.0,
    timeout_seconds: float | None = None,
    retry_exceptions: tuple[type[BaseException], ...] = (Exception,),
    operation_name: str = "external_operation",
) -> R:
    """Execute a zero-arg async callable with retry, exponential backoff, and timeout."""

    @async_retry(
        max_retries=max_retries,
        base_delay=base_delay,
        max_delay=max_delay,
        timeout_seconds=timeout_seconds,
        retry_exceptions=retry_exceptions,
        operation_name=operation_name,
    )
    async def _run() -> R:
        return await func()

    return await _run()
