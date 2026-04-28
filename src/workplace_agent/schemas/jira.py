"""Jira-style request / response DTOs."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

IssueStatus = Literal["To Do", "In Progress", "In Review", "Done", "Blocked"]
IssuePriority = Literal["Low", "Medium", "High", "Critical"]
IssueType = Literal["Bug", "Task", "Story", "Epic"]


class IssueSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    key: str
    summary: str
    description: str | None = None
    status: IssueStatus = "To Do"
    priority: IssuePriority = "Medium"
    issue_type: IssueType = "Task"
    assignee: str | None = None
    reporter: str
    project: str
    labels: list[str] = Field(default_factory=list)
    url: str
    created_at: datetime
    updated_at: datetime


# --- create_issue --------------------------------------------------------


class CreateIssueRequest(BaseModel):
    project: str = Field(min_length=1, max_length=20)
    summary: str = Field(min_length=1, max_length=300)
    description: str | None = None
    issue_type: IssueType = "Task"
    priority: IssuePriority = "Medium"
    assignee: str | None = None
    labels: list[str] = Field(default_factory=list)


class CreateIssueResponse(BaseModel):
    ok: bool = True
    issue: IssueSchema


# --- get_issue -----------------------------------------------------------


class GetIssueRequest(BaseModel):
    key: str = Field(min_length=3, max_length=32)


class GetIssueResponse(BaseModel):
    ok: bool = True
    issue: IssueSchema


# --- transition_issue ----------------------------------------------------


class TransitionIssueRequest(BaseModel):
    key: str
    to_status: IssueStatus | None = None
    assignee: str | None = None

    def is_noop(self) -> bool:
        return self.to_status is None and self.assignee is None


class TransitionIssueResponse(BaseModel):
    ok: bool = True
    issue: IssueSchema
