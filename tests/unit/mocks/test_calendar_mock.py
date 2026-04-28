from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from workplace_agent.schemas.calendar import (
    CreateEventRequest,
    FindFreeSlotRequest,
    ListEventsRequest,
)


@pytest.fixture
def week_range(frozen_now: datetime) -> tuple[datetime, datetime]:
    monday = frozen_now - timedelta(days=frozen_now.weekday())
    monday = monday.replace(hour=0, minute=0, second=0, microsecond=0)
    return monday, monday + timedelta(days=7)


class TestListEvents:
    async def test_seeded_events_present(self, mocks, week_range) -> None:
        time_min, time_max = week_range
        res = await mocks.calendar.list_events(
            ListEventsRequest(time_min=time_min, time_max=time_max)
        )
        summaries = {e.summary for e in res.events}
        assert "Week kickoff" in summaries

    async def test_attendee_filter(self, mocks, week_range) -> None:
        time_min, time_max = week_range
        res = await mocks.calendar.list_events(
            ListEventsRequest(time_min=time_min, time_max=time_max, attendee="bob@example.com")
        )
        for e in res.events:
            assert "bob@example.com" in e.attendees


class TestCreateEvent:
    async def test_create_and_persist(self, mocks, week_range) -> None:
        time_min, time_max = week_range
        start = time_min + timedelta(days=0, hours=14)
        end = start + timedelta(hours=1)
        res = await mocks.calendar.create_event(
            CreateEventRequest(
                summary="Sprint review",
                start=start,
                end=end,
                attendees=["Alice@example.com", "alice@example.com"],
            )
        )
        assert res.event.summary == "Sprint review"
        assert res.event.attendees == ["alice@example.com"]

        listed = await mocks.calendar.list_events(
            ListEventsRequest(time_min=time_min, time_max=time_max)
        )
        assert any(e.summary == "Sprint review" for e in listed.events)

    def test_end_before_start_rejected(self) -> None:
        start = datetime(2026, 4, 27, 10, tzinfo=UTC)
        with pytest.raises(ValueError):
            CreateEventRequest(summary="X", start=start, end=start)


class TestFindFreeSlot:
    async def test_finds_slot_around_busy_events(self, mocks, week_range) -> None:
        time_min, _time_max = week_range
        res = await mocks.calendar.find_free_slot(
            FindFreeSlotRequest(
                time_min=time_min,
                time_max=time_min + timedelta(days=1),
                duration_minutes=60,
                attendees=["alice@example.com"],
            )
        )
        assert res.slots
        slot = res.slots[0]
        assert slot.end - slot.start == timedelta(minutes=60)

    async def test_finds_two_hour_slot_this_week(self, mocks, week_range) -> None:
        time_min, time_max = week_range
        res = await mocks.calendar.find_free_slot(
            FindFreeSlotRequest(
                time_min=time_min,
                time_max=time_max,
                duration_minutes=120,
                attendees=["alice@example.com"],
            )
        )
        assert res.slots
        for slot in res.slots:
            assert (slot.end - slot.start) == timedelta(minutes=120)

    def test_invalid_working_hours(self) -> None:
        t = datetime(2026, 4, 27, 10, tzinfo=UTC)
        with pytest.raises(ValueError):
            FindFreeSlotRequest(
                time_min=t,
                time_max=t + timedelta(hours=5),
                duration_minutes=30,
                working_hours_start=18,
                working_hours_end=9,
            )
