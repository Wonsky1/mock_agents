"""Google-Calendar-style request / response DTOs."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class EventSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str
    summary: str
    start: datetime
    end: datetime
    attendees: list[str] = Field(default_factory=list)
    location: str | None = None
    description: str | None = None


class FreeSlotSchema(BaseModel):
    start: datetime
    end: datetime
    duration_minutes: int = Field(ge=1)


# --- create_event --------------------------------------------------------


class CreateEventRequest(BaseModel):
    summary: str = Field(min_length=1, max_length=300)
    start: datetime
    end: datetime
    attendees: list[str] = Field(default_factory=list)
    location: str | None = None
    description: str | None = None

    @model_validator(mode="after")
    def _validate_range(self) -> CreateEventRequest:
        if self.end <= self.start:
            raise ValueError("end must be after start")
        return self

    @field_validator("attendees")
    @classmethod
    def _dedupe_attendees(cls, v: list[str]) -> list[str]:
        seen: set[str] = set()
        out: list[str] = []
        for email in v:
            e = email.strip().lower()
            if e and e not in seen:
                seen.add(e)
                out.append(e)
        return out


class CreateEventResponse(BaseModel):
    ok: bool = True
    event: EventSchema


# --- list_events ---------------------------------------------------------


class ListEventsRequest(BaseModel):
    time_min: datetime
    time_max: datetime
    attendee: str | None = None

    @model_validator(mode="after")
    def _validate_range(self) -> ListEventsRequest:
        if self.time_max <= self.time_min:
            raise ValueError("time_max must be after time_min")
        return self


class ListEventsResponse(BaseModel):
    ok: bool = True
    events: list[EventSchema]


# --- find_free_slot ------------------------------------------------------


class FindFreeSlotRequest(BaseModel):
    time_min: datetime
    time_max: datetime
    duration_minutes: int = Field(ge=15, le=8 * 60)
    attendees: list[str] = Field(default_factory=list)
    working_hours_start: int = Field(default=9, ge=0, le=23)
    working_hours_end: int = Field(default=18, ge=1, le=24)

    @model_validator(mode="after")
    def _validate_hours(self) -> FindFreeSlotRequest:
        if self.working_hours_end <= self.working_hours_start:
            raise ValueError("working_hours_end must be after working_hours_start")
        if self.time_max <= self.time_min:
            raise ValueError("time_max must be after time_min")
        return self


class FindFreeSlotResponse(BaseModel):
    ok: bool = True
    slots: list[FreeSlotSchema]
    """List of candidate free slots; the first one is the recommended slot."""
