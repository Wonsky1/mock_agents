"""Calendar mock with stateful events and a real free-slot finder."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from workplace_agent.config.logging import get_logger
from workplace_agent.errors import ValidationError
from workplace_agent.mocks.base import MockBackend
from workplace_agent.mocks.seed import calendar_seed
from workplace_agent.models.calendar import CalendarEvent
from workplace_agent.schemas.calendar import (
    CreateEventRequest,
    CreateEventResponse,
    EventSchema,
    FindFreeSlotRequest,
    FindFreeSlotResponse,
    FreeSlotSchema,
    ListEventsRequest,
    ListEventsResponse,
)

logger = get_logger(__name__)


class CalendarMock(MockBackend):
    collection = "calendar"

    # ---- state helpers --------------------------------------------------

    def _state(self) -> dict[str, Any]:
        data = self._read()
        if not data:
            data = calendar_seed(now=self._clock.now())
            self._write(data)
        data.setdefault("events", [])
        return data

    def _parse_events(self, raw: list[dict[str, Any]]) -> list[CalendarEvent]:
        return [CalendarEvent.model_validate(e) for e in raw]

    # ---- endpoints ------------------------------------------------------

    async def create_event(self, request: CreateEventRequest) -> CreateEventResponse:
        await self._injector.maybe_fail(operation="calendar.create_event")
        state = self._state()

        event_id = self._ids.new(prefix="evt_")
        event = CalendarEvent(
            id=event_id,
            summary=request.summary,
            start=request.start,
            end=request.end,
            attendees=request.attendees,
            location=request.location,
            description=request.description,
        )
        state["events"].append(event.model_dump(mode="json"))
        self._write(state)

        logger.info("mock.calendar.create_event", id=event_id, summary=request.summary)
        return CreateEventResponse(event=EventSchema.model_validate(event.model_dump()))

    async def list_events(self, request: ListEventsRequest) -> ListEventsResponse:
        await self._injector.maybe_fail(operation="calendar.list_events")
        state = self._state()
        events = self._parse_events(state["events"])
        events.sort(key=lambda e: e.start)

        result: list[EventSchema] = []
        for e in events:
            if e.end <= request.time_min or e.start >= request.time_max:
                continue
            if request.attendee is not None and request.attendee.lower() not in (
                a.lower() for a in e.attendees
            ):
                continue
            result.append(EventSchema.model_validate(e.model_dump()))
        return ListEventsResponse(events=result)

    async def find_free_slot(self, request: FindFreeSlotRequest) -> FindFreeSlotResponse:
        await self._injector.maybe_fail(operation="calendar.find_free_slot")
        state = self._state()
        events = self._parse_events(state["events"])

        if request.duration_minutes <= 0:
            raise ValidationError("duration_minutes must be positive")

        slots = _scan_for_free_slots(
            events=events,
            time_min=request.time_min,
            time_max=request.time_max,
            duration=timedelta(minutes=request.duration_minutes),
            attendees=request.attendees,
            working_hours=(request.working_hours_start, request.working_hours_end),
        )
        return FindFreeSlotResponse(
            slots=[
                FreeSlotSchema(
                    start=s.start,
                    end=s.end,
                    duration_minutes=request.duration_minutes,
                )
                for s in slots
            ]
        )


# --- free-slot scanner ---------------------------------------------------


class _Slot:
    __slots__ = ("end", "start")

    def __init__(self, start: datetime, end: datetime) -> None:
        self.start = start
        self.end = end


def _scan_for_free_slots(
    *,
    events: list[CalendarEvent],
    time_min: datetime,
    time_max: datetime,
    duration: timedelta,
    attendees: list[str],
    working_hours: tuple[int, int],
) -> list[_Slot]:
    """Return up to three candidate free slots during working hours."""
    attendee_set = {a.lower() for a in attendees}
    relevant = [
        e
        for e in events
        if (not attendee_set) or any(a.lower() in attendee_set for a in e.attendees)
    ]
    relevant.sort(key=lambda e: e.start)

    wh_start, wh_end = working_hours
    candidates: list[_Slot] = []

    day_cursor = time_min
    while day_cursor < time_max and len(candidates) < 3:
        day_start = day_cursor.replace(hour=wh_start, minute=0, second=0, microsecond=0)
        day_end = day_cursor.replace(hour=wh_end, minute=0, second=0, microsecond=0)
        if day_start < time_min:
            day_start = time_min
        if day_end > time_max:
            day_end = time_max

        if day_start >= day_end:
            day_cursor = _next_day(day_cursor)
            continue

        day_events = [e for e in relevant if e.start < day_end and e.end > day_start]
        day_events.sort(key=lambda e: e.start)

        cursor = day_start
        for evt in day_events:
            if evt.start - cursor >= duration:
                candidates.append(_Slot(cursor, cursor + duration))
                if len(candidates) >= 3:
                    break
            cursor = max(cursor, evt.end)

        if len(candidates) < 3 and day_end - cursor >= duration:
            candidates.append(_Slot(cursor, cursor + duration))

        day_cursor = _next_day(day_cursor)

    return candidates


def _next_day(dt: datetime) -> datetime:
    return (dt + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
