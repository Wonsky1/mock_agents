"""Tools exposing the Slack mock to the agent."""

from __future__ import annotations

from collections.abc import Sequence

from workplace_agent.config.logging import get_logger
from workplace_agent.errors import MockAPIError
from workplace_agent.mocks.slack import SlackMock
from workplace_agent.schemas.slack import (
    SearchMessagesRequest,
    SendMessageRequest,
)
from workplace_agent.tools.base import Tool, format_api_error, serialize
from workplace_agent.tools.retry import with_retry

logger = get_logger(__name__)


class SlackToolset:
    """Bundle of Slack tools bound to a concrete :class:`SlackMock`."""

    def __init__(self, mock: SlackMock, *, sender: str = "workplace-agent") -> None:
        self._mock = mock
        self._sender = sender

    def as_tools(self) -> Sequence[Tool]:
        return [self._send(), self._list(), self._search()]

    def _send(self) -> Tool:
        @with_retry()
        async def _impl(channel: str, text: str) -> str:
            try:
                req = SendMessageRequest(channel=channel, text=text)
                res = await self._mock.send_message(req, user=self._sender)
                return serialize(res)
            except MockAPIError as exc:
                return format_api_error(exc, operation="slack.send_message")

        return Tool(
            name="slack_send_message",
            description=(
                "Post a message to a Slack channel. "
                "Use when the user asks to notify, ping, message, or announce "
                "something on Slack."
            ),
            coroutine=_impl,
            args_schema=SendMessageRequest,
        )

    def _list(self) -> Tool:
        @with_retry()
        async def _impl() -> str:
            try:
                return serialize(await self._mock.list_channels())
            except MockAPIError as exc:
                return format_api_error(exc, operation="slack.list_channels")

        return Tool(
            name="slack_list_channels",
            description=(
                "List every Slack channel visible to the agent. Useful to "
                "resolve a channel name before sending a message."
            ),
            coroutine=_impl,
        )

    def _search(self) -> Tool:
        @with_retry()
        async def _impl(query: str, channel: str | None = None, limit: int = 20) -> str:
            try:
                req = SearchMessagesRequest(query=query, channel=channel, limit=limit)
                return serialize(await self._mock.search_messages(req))
            except MockAPIError as exc:
                return format_api_error(exc, operation="slack.search_messages")

        return Tool(
            name="slack_search_messages",
            description="Search the Slack archive for messages matching a query.",
            coroutine=_impl,
            args_schema=SearchMessagesRequest,
        )
