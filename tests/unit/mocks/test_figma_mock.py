from __future__ import annotations

import pytest

from workplace_agent.errors import NotFoundError
from workplace_agent.schemas.figma import (
    AddCommentRequest,
    GetFileInfoRequest,
    ListCommentsRequest,
)


async def test_get_file_info(mocks) -> None:
    res = await mocks.figma.get_file_info(GetFileInfoRequest(file_key="abc123"))
    assert res.file.name == "Mobile Onboarding Mockups"


async def test_unknown_file(mocks) -> None:
    with pytest.raises(NotFoundError):
        await mocks.figma.get_file_info(GetFileInfoRequest(file_key="nope999"))


async def test_add_comment_persists(mocks) -> None:
    res = await mocks.figma.add_comment(
        AddCommentRequest(file_key="abc123", message="LGTM", user="alice@example.com")
    )
    assert res.comment.message == "LGTM"

    listed = await mocks.figma.list_comments(ListCommentsRequest(file_key="abc123"))
    assert any(c.message == "LGTM" for c in listed.comments)


async def test_list_comments_excludes_resolved_by_default(mocks) -> None:
    listed = await mocks.figma.list_comments(ListCommentsRequest(file_key="abc123"))
    assert all(c.resolved is False for c in listed.comments)
