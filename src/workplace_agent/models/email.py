"""Email domain entity."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class EmailMessage(BaseModel):
    id: str
    subject: str
    body: str
    sender: EmailStr
    recipients: list[EmailStr]
    cc: list[EmailStr] = Field(default_factory=list)
    sent_at: datetime
    thread_id: str | None = None
