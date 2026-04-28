from __future__ import annotations

from datetime import UTC, datetime

from workplace_agent.utils.time import (
    FrozenClock,
    SystemClock,
    parse_iso,
    to_iso,
    week_bounds,
)


def test_system_clock_returns_tz_aware() -> None:
    assert SystemClock().now().tzinfo is not None


def test_frozen_clock_constant() -> None:
    moment = datetime(2026, 4, 27, 10, tzinfo=UTC)
    clock = FrozenClock(moment)
    assert clock.now() == moment
    assert clock.now() == moment


def test_frozen_clock_naive_is_utc() -> None:
    naive = datetime(2026, 4, 27, 10)
    clock = FrozenClock(naive)
    assert clock.now().tzinfo is UTC


def test_parse_iso_with_z() -> None:
    assert parse_iso("2026-04-27T10:00:00Z") == datetime(2026, 4, 27, 10, tzinfo=UTC)


def test_to_iso_roundtrip() -> None:
    dt = datetime(2026, 4, 27, 10, tzinfo=UTC)
    assert parse_iso(to_iso(dt)) == dt


def test_week_bounds_monday_based() -> None:
    wed = datetime(2026, 4, 29, 9, 30, tzinfo=UTC)
    start, end = week_bounds(wed)
    assert start.weekday() == 0
    assert (end - start).days == 7
