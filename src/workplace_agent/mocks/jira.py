"""Jira mock with monotonic issue keys and stateful transitions."""

from __future__ import annotations

from typing import Any, cast

from workplace_agent.config.logging import get_logger
from workplace_agent.errors import NotFoundError, ValidationError
from workplace_agent.mocks.base import MockBackend
from workplace_agent.mocks.seed import jira_seed
from workplace_agent.models.jira import JiraIssue
from workplace_agent.schemas.jira import (
    CreateIssueRequest,
    CreateIssueResponse,
    GetIssueRequest,
    GetIssueResponse,
    IssueSchema,
    TransitionIssueRequest,
    TransitionIssueResponse,
)

logger = get_logger(__name__)

# Toy "project" registry. In real Jira this would come from an admin panel.
_VALID_PROJECTS = {"ENG", "DES", "OPS", "QA", "BACK"}


class JiraMock(MockBackend):
    collection = "jira"

    def _state(self) -> dict[str, Any]:
        data = self._read()
        if not data:
            data = jira_seed()
            self._write(data)
        data.setdefault("counters", {})
        data.setdefault("issues", [])
        return data

    def _find(self, state: dict[str, Any], key: str) -> dict[str, Any]:
        for issue in state["issues"]:
            if issue["key"].upper() == key.upper():
                return cast(dict[str, Any], issue)
        raise NotFoundError(f"Issue {key!r} not found", details={"key": key})

    # ---- endpoints ------------------------------------------------------

    async def create_issue(
        self, request: CreateIssueRequest, *, reporter: str
    ) -> CreateIssueResponse:
        await self._injector.maybe_fail(operation="jira.create_issue")
        project = request.project.upper()
        if project not in _VALID_PROJECTS:
            raise ValidationError(
                f"Unknown Jira project {project!r}",
                details={"valid_projects": sorted(_VALID_PROJECTS)},
            )
        state = self._state()
        counter = int(state["counters"].get(project, 0)) + 1
        state["counters"][project] = counter
        key = f"{project}-{counter}"

        now = self._clock.now()
        issue = JiraIssue(
            key=key,
            project=project,
            summary=request.summary,
            description=request.description,
            status="To Do",
            priority=request.priority,
            issue_type=request.issue_type,
            assignee=request.assignee,
            reporter=reporter,
            labels=request.labels,
            created_at=now,
            updated_at=now,
        )
        state["issues"].append(issue.model_dump(mode="json"))
        self._write(state)

        logger.info("mock.jira.create_issue", key=key, summary=request.summary)
        return CreateIssueResponse(issue=self._to_schema(issue))

    async def get_issue(self, request: GetIssueRequest) -> GetIssueResponse:
        await self._injector.maybe_fail(operation="jira.get_issue")
        state = self._state()
        raw = self._find(state, request.key)
        issue = JiraIssue.model_validate(raw)
        return GetIssueResponse(issue=self._to_schema(issue))

    async def transition_issue(self, request: TransitionIssueRequest) -> TransitionIssueResponse:
        await self._injector.maybe_fail(operation="jira.transition_issue")
        if request.is_noop():
            raise ValidationError(
                "Provide at least one of `to_status` or `assignee`",
                details={"key": request.key},
            )
        state = self._state()
        raw = self._find(state, request.key)
        issue = JiraIssue.model_validate(raw)

        if request.to_status is not None:
            issue.status = request.to_status
        if request.assignee is not None:
            issue.assignee = request.assignee
        issue.updated_at = self._clock.now()

        # Replace in state list
        for idx, existing in enumerate(state["issues"]):
            if existing["key"].upper() == issue.key.upper():
                state["issues"][idx] = issue.model_dump(mode="json")
                break
        self._write(state)

        logger.info(
            "mock.jira.transition_issue",
            key=issue.key,
            status=issue.status,
            assignee=issue.assignee,
        )
        return TransitionIssueResponse(issue=self._to_schema(issue))

    # ---- helpers --------------------------------------------------------

    def _to_schema(self, issue: JiraIssue) -> IssueSchema:
        payload = issue.model_dump()
        payload["url"] = f"https://jira.example.com/browse/{issue.key}"
        return IssueSchema.model_validate(payload)
