from __future__ import annotations

import json
from datetime import timedelta


async def _call(tool, **kwargs) -> dict:
    raw = await tool.ainvoke(kwargs)
    return json.loads(raw)


async def test_slack_send_ok(tools) -> None:
    by_name = tools.by_name()
    data = await _call(by_name["slack_send_message"], channel="#engineering", text="hi")
    assert data["ok"] is True


async def test_slack_send_unknown_channel_returns_error_string(tools) -> None:
    by_name = tools.by_name()
    data = await _call(by_name["slack_send_message"], channel="#nope", text="hi")
    assert data["ok"] is False
    assert data["error"] == "NotFoundError"
    assert data["status"] == 404


async def test_calendar_create_then_list(tools, frozen_now) -> None:
    by_name = tools.by_name()
    start = (frozen_now + timedelta(hours=3)).isoformat()
    end = (frozen_now + timedelta(hours=4)).isoformat()
    res = await _call(
        by_name["calendar_create_event"],
        summary="Sync",
        start=start,
        end=end,
        attendees=["alice@example.com"],
    )
    assert res["ok"] is True

    list_res = await _call(
        by_name["calendar_list_events"],
        time_min=frozen_now.isoformat(),
        time_max=(frozen_now + timedelta(days=1)).isoformat(),
    )
    summaries = [e["summary"] for e in list_res["events"]]
    assert "Sync" in summaries


async def test_jira_create_assign_and_get(tools) -> None:
    by_name = tools.by_name()
    created = await _call(
        by_name["jira_create_issue"],
        project="ENG",
        summary="Login bug",
        issue_type="Bug",
    )
    key = created["issue"]["key"]

    transitioned = await _call(
        by_name["jira_transition_issue"],
        key=key,
        assignee="alice@example.com",
    )
    assert transitioned["issue"]["assignee"] == "alice@example.com"

    fetched = await _call(by_name["jira_get_issue"], key=key)
    assert fetched["issue"]["assignee"] == "alice@example.com"


async def test_email_send_and_search(tools) -> None:
    by_name = tools.by_name()
    sent = await _call(
        by_name["email_send"],
        to=["bob@example.com"],
        subject="Weekly summary",
        body="All good.",
    )
    assert sent["ok"] is True

    found = await _call(by_name["email_search"], query="summary")
    assert any("Weekly summary" in e["subject"] for e in found["emails"])


async def test_figma_add_comment_and_list(tools) -> None:
    by_name = tools.by_name()
    added = await _call(
        by_name["figma_add_comment"],
        file_key="abc123",
        message="LGTM",
    )
    assert added["comment"]["message"] == "LGTM"

    listed = await _call(by_name["figma_list_comments"], file_key="abc123")
    assert any(c["message"] == "LGTM" for c in listed["comments"])


def test_tool_registry_caches(tools) -> None:
    first = tools.all()
    second = tools.all()
    assert [t.name for t in first] == [t.name for t in second]


def test_tool_openai_serialisation(tools) -> None:
    by_name = tools.by_name()
    payload = by_name["slack_send_message"].to_openai_tool()
    assert payload["type"] == "function"
    assert payload["function"]["name"] == "slack_send_message"
    params = payload["function"]["parameters"]
    assert params["type"] == "object"
    assert "channel" in params["properties"]
    assert "text" in params["properties"]


def test_noarg_tool_openai_serialisation(tools) -> None:
    by_name = tools.by_name()
    payload = by_name["slack_list_channels"].to_openai_tool()
    assert payload["function"]["parameters"]["type"] == "object"
    assert payload["function"]["parameters"]["properties"] == {}
