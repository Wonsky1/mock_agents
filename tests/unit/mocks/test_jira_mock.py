from __future__ import annotations

import pytest

from workplace_agent.errors import NotFoundError, ValidationError
from workplace_agent.schemas.jira import (
    CreateIssueRequest,
    GetIssueRequest,
    TransitionIssueRequest,
)


async def test_create_increments_counter(mocks) -> None:
    issue1 = await mocks.jira.create_issue(
        CreateIssueRequest(project="ENG", summary="Fix login bug", issue_type="Bug"),
        reporter="alice@example.com",
    )
    issue2 = await mocks.jira.create_issue(
        CreateIssueRequest(project="ENG", summary="Add telemetry"),
        reporter="alice@example.com",
    )
    # Seed holds ENG-41; next ones must be ENG-42, ENG-43
    assert issue1.issue.key == "ENG-42"
    assert issue2.issue.key == "ENG-43"
    assert issue1.issue.url.endswith("/ENG-42")


async def test_create_rejects_unknown_project(mocks) -> None:
    with pytest.raises(ValidationError):
        await mocks.jira.create_issue(
            CreateIssueRequest(project="ZZZ", summary="x"),
            reporter="alice@example.com",
        )


async def test_get_issue(mocks) -> None:
    res = await mocks.jira.get_issue(GetIssueRequest(key="ENG-41"))
    assert res.issue.summary.startswith("Flaky")


async def test_get_missing_raises(mocks) -> None:
    with pytest.raises(NotFoundError):
        await mocks.jira.get_issue(GetIssueRequest(key="ENG-999"))


async def test_transition_status_and_assignee(mocks) -> None:
    res = await mocks.jira.transition_issue(
        TransitionIssueRequest(key="ENG-41", to_status="Done", assignee="alice@example.com")
    )
    assert res.issue.status == "Done"
    assert res.issue.assignee == "alice@example.com"


async def test_transition_noop_rejected(mocks) -> None:
    with pytest.raises(ValidationError):
        await mocks.jira.transition_issue(TransitionIssueRequest(key="ENG-41"))


async def test_persistence_across_calls(mocks) -> None:
    await mocks.jira.transition_issue(TransitionIssueRequest(key="ENG-41", to_status="In Review"))
    fetched = await mocks.jira.get_issue(GetIssueRequest(key="ENG-41"))
    assert fetched.issue.status == "In Review"
