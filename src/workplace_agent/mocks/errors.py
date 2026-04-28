"""Error-injection strategy for the mock API layer.

A :class:`ErrorInjector` is consulted by every mock endpoint *before* doing
real work. Depending on configuration it may raise one of the
:mod:`workplace_agent.errors` exceptions so the agent can exercise its error
handling paths.
"""

from __future__ import annotations

import asyncio
import random

from workplace_agent.config.logging import get_logger
from workplace_agent.config.settings import ErrorMode
from workplace_agent.errors import NotFoundError, RateLimitError
from workplace_agent.errors import TimeoutError as MockTimeoutError

logger = get_logger(__name__)


class ErrorInjector:
    """Deterministic-by-default error injector.

    Parameters
    ----------
    mode:
        Which kind of failure to emulate. ``NONE`` disables injection.
    error_rate:
        Only used by :attr:`ErrorMode.FLAKY`. Probability [0, 1] that any
        call fails.
    latency_ms:
        Synthetic latency added to every call, regardless of mode.
    seed:
        RNG seed so tests remain deterministic.
    """

    __slots__ = ("_rng", "error_rate", "latency_ms", "mode", "seed")

    def __init__(
        self,
        *,
        mode: ErrorMode = ErrorMode.NONE,
        error_rate: float = 0.0,
        latency_ms: int = 0,
        seed: int = 42,
    ) -> None:
        self.mode = mode
        self.error_rate = error_rate
        self.latency_ms = latency_ms
        self.seed = seed
        self._rng = random.Random(seed)  # noqa: S311 - deterministic test RNG

    async def maybe_fail(self, *, operation: str) -> None:
        """Call at the top of every (async) mock endpoint."""
        if self.latency_ms > 0:
            await asyncio.sleep(self.latency_ms / 1000.0)

        if self.mode is ErrorMode.NONE:
            return

        if self.mode is ErrorMode.RATE_LIMIT:
            logger.info("mock.inject.rate_limit", operation=operation)
            raise RateLimitError(
                "Rate limit exceeded. Retry after 1s.",
                details={"operation": operation, "retry_after": 1},
            )

        if self.mode is ErrorMode.TIMEOUT:
            logger.info("mock.inject.timeout", operation=operation)
            raise MockTimeoutError(
                "Upstream timed out.",
                details={"operation": operation},
            )

        if self.mode is ErrorMode.NOT_FOUND:
            logger.info("mock.inject.not_found", operation=operation)
            raise NotFoundError(
                "Requested entity not found.",
                details={"operation": operation},
            )

        if self.mode is ErrorMode.FLAKY and self._rng.random() < self.error_rate:
            logger.info("mock.inject.flaky", operation=operation)
            raise RateLimitError(
                "Transient error. Please retry.",
                details={"operation": operation},
            )
