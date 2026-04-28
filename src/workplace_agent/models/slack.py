"""Slack domain entities."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class SlackChannel(BaseModel):
    model_config = ConfigDict(frozen=False)

    id: str
    name: str
    is_member: bool = True


class SlackMessage(BaseModel):
    ts: str
    channel_id: str
    channel_name: str
    text: str
    user: str
