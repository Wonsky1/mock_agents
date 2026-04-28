"""Transient-error retry wrapper for async tool invocations.

Uses ``tenacity`` for exponential backoff with jitter. Only retries on the
transient subset of :class:`MockAPIError` (rate limit + timeout). Terminal
errors (``ValidationError``, ``NotFoundError``) bubble up immediately so the
LLM can reason about them.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from functools import wraps
from typing import Any, ParamSpec, TypeVar

from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential_jitter,
)

from workplace_agent.config.logging import get_logger
from workplace_agent.errors import RateLimitError
from workplace_agent.errors import TimeoutError as MockTimeoutError

logger = get_logger(__name__)

P = ParamSpec("P")
R = TypeVar("R")

_TRANSIENT = (RateLimitError, MockTimeoutError)


def with_retry(
    *, max_attempts: int = 3, initial: float = 0.2, maximum: float = 2.0
) -> Callable[[Callable[P, Awaitable[R]]], Callable[P, Awaitable[R]]]:
    """Decorator: retry an async callable on transient errors with backoff + jitter.

    Tenacity's ``retry`` detects async functions and handles the coroutine
    machinery, so this is a thin passthrough for type-preservation.
    """

    def _decorator(func: Callable[P, Awaitable[R]]) -> Callable[P, Awaitable[R]]:
        retrying = retry(
            reraise=True,
            stop=stop_after_attempt(max_attempts),
            wait=wait_exponential_jitter(initial=initial, max=maximum, jitter=0.1),
            retry=retry_if_exception_type(_TRANSIENT),
            before_sleep=_log_retry,
        )(func)

        @wraps(func)
        async def _wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            return await retrying(*args, **kwargs)

        return _wrapper

    return _decorator


def _log_retry(retry_state: Any) -> None:  # pragma: no cover - logging only
    exc = retry_state.outcome.exception() if retry_state.outcome else None
    logger.warning(
        "tool.retry",
        attempt=retry_state.attempt_number,
        exception=exc.__class__.__name__ if exc else None,
    )
