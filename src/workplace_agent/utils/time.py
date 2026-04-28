"""Time / date helpers.

A tiny :class:`Clock` abstraction is exposed so tests can freeze time
without monkey-patching ``datetime``.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone
from typing import Protocol, runtime_checkable


@runtime_checkable
class Clock(Protocol):
    """A clock that returns timezone-aware datetimes."""

    def now(self) -> datetime: ...


class SystemClock:
    """Default clock backed by :func:`datetime.now`."""

    def __init__(self, tz: timezone = UTC) -> None:
        self._tz = tz

    def now(self) -> datetime:
        return datetime.now(tz=self._tz)


class FrozenClock:
    """Test helper: always returns the same instant."""

    def __init__(self, moment: datetime) -> None:
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=UTC)
        self._moment = moment

    def now(self) -> datetime:
        return self._moment


def parse_iso(value: str) -> datetime:
    """Parse an ISO-8601 string; naive values are interpreted as UTC."""
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt


def to_iso(dt: datetime) -> str:
    """Serialise a datetime as ISO-8601 with explicit offset."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.isoformat()


def week_bounds(reference: datetime) -> tuple[datetime, datetime]:
    """Return (Monday 00:00, next-Monday 00:00) in the same timezone."""
    if reference.tzinfo is None:
        reference = reference.replace(tzinfo=UTC)
    start_date = reference.date() - timedelta(days=reference.weekday())
    start = datetime(start_date.year, start_date.month, start_date.day, tzinfo=reference.tzinfo)
    end = start + timedelta(days=7)
    return start, end
