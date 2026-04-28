"""Figma request / response DTOs."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class FigmaFileSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    key: str
    name: str
    last_modified: datetime
    version: str
    thumbnail_url: str | None = None


class FigmaCommentSchema(BaseModel):
    id: str
    file_key: str
    message: str
    user: str
    created_at: datetime
    resolved: bool = False


# --- get_file_info -------------------------------------------------------


class GetFileInfoRequest(BaseModel):
    file_key: str = Field(min_length=3)


class GetFileInfoResponse(BaseModel):
    ok: bool = True
    file: FigmaFileSchema


# --- add_comment ---------------------------------------------------------


class AddCommentRequest(BaseModel):
    file_key: str = Field(min_length=3)
    message: str = Field(min_length=1, max_length=2_000)


class AddCommentResponse(BaseModel):
    ok: bool = True
    comment: FigmaCommentSchema


# --- list_comments -------------------------------------------------------


class ListCommentsRequest(BaseModel):
    file_key: str = Field(min_length=3)
    include_resolved: bool = False


class ListCommentsResponse(BaseModel):
    ok: bool = True
    comments: list[FigmaCommentSchema]
