"""Jira domain entity."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

IssueStatus = Literal["To Do", "In Progress", "In Review", "Done", "Blocked"]
IssuePriority = Literal["Low", "Medium", "High", "Critical"]
IssueType = Literal["Bug", "Task", "Story", "Epic"]


class JiraIssue(BaseModel):
    key: str
    project: str
    summary: str
    description: str | None = None
    status: IssueStatus = "To Do"
    priority: IssuePriority = "Medium"
    issue_type: IssueType = "Task"
    assignee: str | None = None
    reporter: str
    labels: list[str] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
