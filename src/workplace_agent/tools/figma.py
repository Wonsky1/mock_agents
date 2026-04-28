"""Tools exposing the Figma mock to the agent."""

from __future__ import annotations

from collections.abc import Sequence

from workplace_agent.config.logging import get_logger
from workplace_agent.errors import MockAPIError
from workplace_agent.mocks.figma import FigmaMock
from workplace_agent.schemas.figma import (
    AddCommentRequest,
    GetFileInfoRequest,
    ListCommentsRequest,
)
from workplace_agent.tools.base import Tool, format_api_error, serialize
from workplace_agent.tools.retry import with_retry

logger = get_logger(__name__)


class FigmaToolset:
    def __init__(self, mock: FigmaMock, *, current_user: str) -> None:
        self._mock = mock
        self._current_user = current_user

    def as_tools(self) -> Sequence[Tool]:
        return [self._get(), self._add(), self._list()]

    def _get(self) -> Tool:
        @with_retry()
        async def _impl(file_key: str) -> str:
            try:
                return serialize(
                    await self._mock.get_file_info(GetFileInfoRequest(file_key=file_key))
                )
            except MockAPIError as exc:
                return format_api_error(exc, operation="figma.get_file_info")

        return Tool(
            name="figma_get_file_info",
            description="Return metadata (name, version, last modified) for a Figma file.",
            coroutine=_impl,
            args_schema=GetFileInfoRequest,
        )

    def _add(self) -> Tool:
        @with_retry()
        async def _impl(file_key: str, message: str) -> str:
            try:
                req = AddCommentRequest(file_key=file_key, message=message)
                return serialize(await self._mock.add_comment(req, user=self._current_user))
            except MockAPIError as exc:
                return format_api_error(exc, operation="figma.add_comment")

        return Tool(
            name="figma_add_comment",
            description="Add a comment to a Figma file on behalf of the current user.",
            coroutine=_impl,
            args_schema=AddCommentRequest,
        )

    def _list(self) -> Tool:
        @with_retry()
        async def _impl(file_key: str, include_resolved: bool = False) -> str:
            try:
                req = ListCommentsRequest(file_key=file_key, include_resolved=include_resolved)
                return serialize(await self._mock.list_comments(req))
            except MockAPIError as exc:
                return format_api_error(exc, operation="figma.list_comments")

        return Tool(
            name="figma_list_comments",
            description="List comments on a Figma file (open only by default).",
            coroutine=_impl,
            args_schema=ListCommentsRequest,
        )
