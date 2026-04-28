"""Tools exposing the calendar mock to the agent."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime

from workplace_agent.config.logging import get_logger
from workplace_agent.errors import MockAPIError
from workplace_agent.mocks.calendar import CalendarMock
from workplace_agent.schemas.calendar import (
    CreateEventRequest,
    FindFreeSlotRequest,
    ListEventsRequest,
)
from workplace_agent.tools.base import Tool, format_api_error, serialize
from workplace_agent.tools.retry import with_retry

logger = get_logger(__name__)


class CalendarToolset:
    def __init__(self, mock: CalendarMock) -> None:
        self._mock = mock

    def as_tools(self) -> Sequence[Tool]:
        return [self._create(), self._list(), self._find_free()]

    def _create(self) -> Tool:
        @with_retry()
        async def _impl(
            summary: str,
            start: datetime,
            end: datetime,
            attendees: list[str] | None = None,
            location: str | None = None,
            description: str | None = None,
        ) -> str:
            try:
                req = CreateEventRequest(
                    summary=summary,
                    start=start,
                    end=end,
                    attendees=attendees or [],
                    location=location,
                    description=description,
                )
                return serialize(await self._mock.create_event(req))
            except MockAPIError as exc:
                return format_api_error(exc, operation="calendar.create_event")

        return Tool(
            name="calendar_create_event",
            description=(
                "Create a calendar event. Use ISO-8601 UTC timestamps for "
                "`start` and `end`. `attendees` is a list of email addresses."
            ),
            coroutine=_impl,
            args_schema=CreateEventRequest,
        )

    def _list(self) -> Tool:
        @with_retry()
        async def _impl(
            time_min: datetime,
            time_max: datetime,
            attendee: str | None = None,
        ) -> str:
            try:
                req = ListEventsRequest(time_min=time_min, time_max=time_max, attendee=attendee)
                return serialize(await self._mock.list_events(req))
            except MockAPIError as exc:
                return format_api_error(exc, operation="calendar.list_events")

        return Tool(
            name="calendar_list_events",
            description=(
                "List calendar events between `time_min` and `time_max` "
                "(ISO-8601 UTC). Filter by `attendee` email to scope to a "
                "single person's schedule."
            ),
            coroutine=_impl,
            args_schema=ListEventsRequest,
        )

    def _find_free(self) -> Tool:
        @with_retry()
        async def _impl(
            time_min: datetime,
            time_max: datetime,
            duration_minutes: int,
            attendees: list[str] | None = None,
            working_hours_start: int = 9,
            working_hours_end: int = 18,
        ) -> str:
            try:
                req = FindFreeSlotRequest(
                    time_min=time_min,
                    time_max=time_max,
                    duration_minutes=duration_minutes,
                    attendees=attendees or [],
                    working_hours_start=working_hours_start,
                    working_hours_end=working_hours_end,
                )
                return serialize(await self._mock.find_free_slot(req))
            except MockAPIError as exc:
                return format_api_error(exc, operation="calendar.find_free_slot")

        return Tool(
            name="calendar_find_free_slot",
            description=(
                "Scan `time_min` to `time_max` (ISO-8601 UTC) and return up "
                "to three free slots of length `duration_minutes` for the "
                "given attendees during working hours."
            ),
            coroutine=_impl,
            args_schema=FindFreeSlotRequest,
        )
