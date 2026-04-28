from __future__ import annotations

import pytest

from workplace_agent.config.settings import ErrorMode
from workplace_agent.errors import NotFoundError, RateLimitError
from workplace_agent.errors import TimeoutError as MockTimeoutError
from workplace_agent.mocks.errors import ErrorInjector


async def test_none_mode_passes() -> None:
    await ErrorInjector(mode=ErrorMode.NONE).maybe_fail(operation="op")


@pytest.mark.parametrize(
    ("mode", "exc"),
    [
        (ErrorMode.RATE_LIMIT, RateLimitError),
        (ErrorMode.TIMEOUT, MockTimeoutError),
        (ErrorMode.NOT_FOUND, NotFoundError),
    ],
)
async def test_deterministic_failures(mode: ErrorMode, exc: type[Exception]) -> None:
    injector = ErrorInjector(mode=mode)
    with pytest.raises(exc):
        await injector.maybe_fail(operation="op")


async def test_flaky_deterministic_with_seed() -> None:
    first = ErrorInjector(mode=ErrorMode.FLAKY, error_rate=1.0, seed=1)
    second = ErrorInjector(mode=ErrorMode.FLAKY, error_rate=1.0, seed=1)
    with pytest.raises(RateLimitError):
        await first.maybe_fail(operation="op")
    with pytest.raises(RateLimitError):
        await second.maybe_fail(operation="op")


async def test_flaky_zero_rate_passes() -> None:
    injector = ErrorInjector(mode=ErrorMode.FLAKY, error_rate=0.0)
    for _ in range(10):
        await injector.maybe_fail(operation="op")


async def test_latency_delay(monkeypatch: pytest.MonkeyPatch) -> None:
    delays: list[float] = []

    async def _fake_sleep(seconds: float) -> None:
        delays.append(seconds)

    monkeypatch.setattr("workplace_agent.mocks.errors.asyncio.sleep", _fake_sleep)
    injector = ErrorInjector(mode=ErrorMode.NONE, latency_ms=125)
    await injector.maybe_fail(operation="op")
    assert delays == [0.125]
