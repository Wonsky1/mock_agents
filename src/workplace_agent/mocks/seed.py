"""Deterministic seed data for the mock APIs.

Loaded on first run (when the JSON files don't yet exist) so the demo
starts with some plausible content. Kept in pure Python so data and
schema evolve together.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any


def _iso(dt: datetime) -> str:
    return dt.isoformat()


def slack_seed() -> dict[str, Any]:
    return {
        "channels": [
            {"id": "C0ENG001", "name": "engineering", "is_member": True},
            {"id": "C0DES001", "name": "design", "is_member": True},
            {"id": "C0BKD001", "name": "backend-team", "is_member": True},
            {"id": "C0GEN001", "name": "general", "is_member": True},
            {"id": "C0RAND01", "name": "random", "is_member": False},
        ],
        "messages": [],
    }


def calendar_seed(*, now: datetime | None = None) -> dict[str, Any]:
    now = now or datetime.now(tz=UTC)
    # Put a couple of events in the current week so Scenario C has data.
    monday = now - timedelta(days=now.weekday())
    monday = monday.replace(hour=0, minute=0, second=0, microsecond=0)

    events = [
        {
            "id": "evt_kickoff",
            "summary": "Week kickoff",
            "start": _iso(monday.replace(hour=10)),
            "end": _iso(monday.replace(hour=11)),
            "attendees": ["alice@example.com", "bob@example.com"],
            "location": "Zoom",
            "description": "Weekly sync",
            "organizer": "bob@example.com",
        },
        {
            "id": "evt_1on1",
            "summary": "1:1 with manager",
            "start": _iso((monday + timedelta(days=2)).replace(hour=15)),
            "end": _iso((monday + timedelta(days=2)).replace(hour=15, minute=30)),
            "attendees": ["alice@example.com", "carol@example.com"],
            "location": "Meet",
            "organizer": "carol@example.com",
        },
        {
            "id": "evt_review",
            "summary": "Design review",
            "start": _iso((monday + timedelta(days=3)).replace(hour=11)),
            "end": _iso((monday + timedelta(days=3)).replace(hour=12)),
            "attendees": ["alice@example.com", "design@example.com"],
            "location": "Figma room",
            "organizer": "alice@example.com",
        },
    ]
    return {"events": events}


def jira_seed() -> dict[str, Any]:
    now = datetime.now(tz=UTC)
    return {
        "counters": {"ENG": 41, "DES": 12},
        "issues": [
            {
                "key": "ENG-41",
                "project": "ENG",
                "summary": "Flaky login redirect",
                "description": "Sometimes the login form redirects in a loop.",
                "status": "In Progress",
                "priority": "Medium",
                "issue_type": "Bug",
                "assignee": "bob@example.com",
                "reporter": "alice@example.com",
                "labels": ["auth"],
                "created_at": _iso(now - timedelta(days=3)),
                "updated_at": _iso(now - timedelta(days=1)),
            }
        ],
    }


def figma_seed() -> dict[str, Any]:
    now = datetime.now(tz=UTC)
    return {
        "files": [
            {
                "key": "abc123",
                "name": "Mobile Onboarding Mockups",
                "last_modified": _iso(now - timedelta(hours=4)),
                "version": "7",
                "thumbnail_url": "https://figma.example.com/thumbs/abc123.png",
            }
        ],
        "comments": [
            {
                "id": "cmt_0001",
                "file_key": "abc123",
                "message": "Please review the CTA button contrast.",
                "user": "design@example.com",
                "created_at": _iso(now - timedelta(hours=3)),
                "resolved": False,
            }
        ],
    }


def email_seed() -> dict[str, Any]:
    return {"counters": {"id": 1}, "emails": []}
