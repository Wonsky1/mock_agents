"""Figma domain entities."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class FigmaFile(BaseModel):
    key: str
    name: str
    last_modified: datetime
    version: str
    thumbnail_url: str | None = None


class FigmaComment(BaseModel):
    id: str
    file_key: str
    message: str
    user: str
    created_at: datetime
    resolved: bool = False
