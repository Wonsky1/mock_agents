"""Slack request / response DTOs."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ChannelSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str
    name: str
    is_member: bool = True


class MessageSchema(BaseModel):
    ts: str
    text: str
    user: str
    channel: str


# --- send_message --------------------------------------------------------


class SendMessageRequest(BaseModel):
    channel: str = Field(min_length=1, description="Channel id (Cxxx) or #name")
    text: str = Field(min_length=1, max_length=4_000)

    @field_validator("channel")
    @classmethod
    def _strip_channel(cls, v: str) -> str:
        return v.strip()


class SendMessageResponse(BaseModel):
    ok: bool = True
    ts: str
    channel: str


# --- list_channels -------------------------------------------------------


class ListChannelsResponse(BaseModel):
    ok: bool = True
    channels: list[ChannelSchema]


# --- search_messages -----------------------------------------------------


class SearchMessagesRequest(BaseModel):
    query: str = Field(min_length=1, max_length=200)
    channel: str | None = None
    limit: int = Field(default=20, ge=1, le=100)


class SearchMessagesResponse(BaseModel):
    ok: bool = True
    messages: list[MessageSchema]
