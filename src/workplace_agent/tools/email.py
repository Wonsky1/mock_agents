"""Tools exposing the email mock to the agent."""

from __future__ import annotations

from collections.abc import Sequence

from workplace_agent.config.logging import get_logger
from workplace_agent.errors import MockAPIError
from workplace_agent.mocks.email import EmailMock
from workplace_agent.schemas.email import SearchEmailRequest, SendEmailRequest
from workplace_agent.tools.base import Tool, format_api_error, serialize
from workplace_agent.tools.retry import with_retry

logger = get_logger(__name__)


class EmailToolset:
    def __init__(self, mock: EmailMock, *, current_user: str) -> None:
        self._mock = mock
        self._current_user = current_user

    def as_tools(self) -> Sequence[Tool]:
        return [self._send(), self._search()]

    def _send(self) -> Tool:
        @with_retry()
        async def _impl(to: list[str], subject: str, body: str, cc: list[str] | None = None) -> str:
            try:
                req = SendEmailRequest(to=to, subject=subject, body=body, cc=cc or [])
                return serialize(await self._mock.send_email(req, sender=self._current_user))
            except MockAPIError as exc:
                return format_api_error(exc, operation="email.send_email")

        return Tool(
            name="email_send",
            description=(
                "Send an email. `to` and `cc` are lists of email addresses. "
                "The sender is always the current user of the agent."
            ),
            coroutine=_impl,
            args_schema=SendEmailRequest,
        )

    def _search(self) -> Tool:
        @with_retry()
        async def _impl(query: str, limit: int = 20) -> str:
            try:
                return serialize(
                    await self._mock.search_email(SearchEmailRequest(query=query, limit=limit))
                )
            except MockAPIError as exc:
                return format_api_error(exc, operation="email.search_email")

        return Tool(
            name="email_search",
            description="Search previously sent emails by subject or body content.",
            coroutine=_impl,
            args_schema=SearchEmailRequest,
        )
