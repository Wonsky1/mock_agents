from __future__ import annotations

import pytest

from workplace_agent.errors import (
    NotFoundError,
    RateLimitError,
    ValidationError,
)
from workplace_agent.tools.retry import with_retry


async def test_retries_on_rate_limit_then_succeeds() -> None:
    calls = {"n": 0}

    @with_retry(max_attempts=3, initial=0.0, maximum=0.01)
    async def _fn() -> str:
        calls["n"] += 1
        if calls["n"] < 3:
            raise RateLimitError("slow down")
        return "ok"

    assert await _fn() == "ok"
    assert calls["n"] == 3


async def test_gives_up_after_max_attempts() -> None:
    @with_retry(max_attempts=2, initial=0.0, maximum=0.01)
    async def _fn() -> None:
        raise RateLimitError("always")

    with pytest.raises(RateLimitError):
        await _fn()


async def test_does_not_retry_on_validation() -> None:
    calls = {"n": 0}

    @with_retry(max_attempts=5, initial=0.0, maximum=0.01)
    async def _fn() -> None:
        calls["n"] += 1
        raise ValidationError("bad input")

    with pytest.raises(ValidationError):
        await _fn()
    assert calls["n"] == 1


async def test_does_not_retry_on_not_found() -> None:
    calls = {"n": 0}

    @with_retry(max_attempts=5, initial=0.0, maximum=0.01)
    async def _fn() -> None:
        calls["n"] += 1
        raise NotFoundError("missing")

    with pytest.raises(NotFoundError):
        await _fn()
    assert calls["n"] == 1
