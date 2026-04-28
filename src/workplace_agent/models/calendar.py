"""Calendar domain entity."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class CalendarEvent(BaseModel):
    id: str
    summary: str
    start: datetime
    end: datetime
    attendees: list[str] = Field(default_factory=list)
    location: str | None = None
    description: str | None = None
    organizer: str | None = None
