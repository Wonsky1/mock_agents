"""Gmail-style email request / response DTOs."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class EmailSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str
    subject: str
    body: str
    sender: EmailStr
    recipients: list[EmailStr]
    cc: list[EmailStr] = Field(default_factory=list)
    sent_at: datetime
    thread_id: str | None = None


# --- send_email ----------------------------------------------------------


class SendEmailRequest(BaseModel):
    to: list[EmailStr] = Field(min_length=1)
    subject: str = Field(min_length=1, max_length=300)
    body: str = Field(min_length=1)
    cc: list[EmailStr] = Field(default_factory=list)

    @field_validator("to", "cc")
    @classmethod
    def _lower(cls, v: list[str]) -> list[str]:
        return [email.lower() for email in v]


class SendEmailResponse(BaseModel):
    ok: bool = True
    email: EmailSchema


# --- search_email --------------------------------------------------------


class SearchEmailRequest(BaseModel):
    query: str = Field(min_length=1, max_length=200)
    limit: int = Field(default=20, ge=1, le=100)


class SearchEmailResponse(BaseModel):
    ok: bool = True
    emails: list[EmailSchema]
