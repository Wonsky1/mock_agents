"""Response envelope shared by every mock API."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class OkResponse(BaseModel):
    """Minimal response envelope indicating success."""

    model_config = ConfigDict(frozen=True)

    ok: bool = True
