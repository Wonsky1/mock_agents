"""Tools exposing the Jira mock to the agent."""

from __future__ import annotations

from collections.abc import Sequence

from workplace_agent.config.logging import get_logger
from workplace_agent.errors import MockAPIError
from workplace_agent.mocks.jira import JiraMock
from workplace_agent.schemas.jira import (
    CreateIssueRequest,
    GetIssueRequest,
    TransitionIssueRequest,
)
from workplace_agent.tools.base import Tool, format_api_error, serialize
from workplace_agent.tools.retry import with_retry

logger = get_logger(__name__)


class JiraToolset:
    def __init__(self, mock: JiraMock, *, current_user: str) -> None:
        self._mock = mock
        self._current_user = current_user

    def as_tools(self) -> Sequence[Tool]:
        return [self._create(), self._get(), self._transition()]

    def _create(self) -> Tool:
        @with_retry()
        async def _impl(
            project: str,
            summary: str,
            description: str | None = None,
            issue_type: str = "Task",
            priority: str = "Medium",
            assignee: str | None = None,
            labels: list[str] | None = None,
        ) -> str:
            try:
                req = CreateIssueRequest(
                    project=project,
                    summary=summary,
                    description=description,
                    issue_type=issue_type,
                    priority=priority,
                    assignee=assignee,
                    labels=labels or [],
                )
                return serialize(await self._mock.create_issue(req, reporter=self._current_user))
            except MockAPIError as exc:
                return format_api_error(exc, operation="jira.create_issue")

        return Tool(
            name="jira_create_issue",
            description=(
                "Create a Jira issue. `project` is the project key "
                "(e.g. 'ENG'). Available projects: ENG, DES, OPS, QA, BACK. "
                "Use `assignee` email to assign immediately."
            ),
            coroutine=_impl,
            args_schema=CreateIssueRequest,
        )

    def _get(self) -> Tool:
        @with_retry()
        async def _impl(key: str) -> str:
            try:
                return serialize(await self._mock.get_issue(GetIssueRequest(key=key)))
            except MockAPIError as exc:
                return format_api_error(exc, operation="jira.get_issue")

        return Tool(
            name="jira_get_issue",
            description="Fetch a single Jira issue by its key (e.g. ENG-42).",
            coroutine=_impl,
            args_schema=GetIssueRequest,
        )

    def _transition(self) -> Tool:
        @with_retry()
        async def _impl(
            key: str,
            to_status: str | None = None,
            assignee: str | None = None,
        ) -> str:
            try:
                req = TransitionIssueRequest(
                    key=key,
                    to_status=to_status,
                    assignee=assignee,
                )
                return serialize(await self._mock.transition_issue(req))
            except MockAPIError as exc:
                return format_api_error(exc, operation="jira.transition_issue")

        return Tool(
            name="jira_transition_issue",
            description=(
                "Change a Jira issue's status and/or assignee. Provide at "
                "least one of `to_status` ('To Do', 'In Progress', "
                "'In Review', 'Done', 'Blocked') or `assignee` (email)."
            ),
            coroutine=_impl,
            args_schema=TransitionIssueRequest,
        )
