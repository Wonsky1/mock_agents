"""Exercises the ``except MockAPIError`` branch of every tool.

Each toolset points at a Mock configured with an error-injecting
:class:`ErrorInjector`, then the tool is invoked and the error is asserted
to be serialised as a JSON string (not propagated).
"""

from __future__ import annotations

import json
from datetime import timedelta

import pytest

from workplace_agent.config.settings import ErrorMode, Settings
from workplace_agent.mocks.base import IdFactory, SequentialIdFactory
from workplace_agent.mocks.calendar import CalendarMock
from workplace_agent.mocks.email import EmailMock
from workplace_agent.mocks.errors import ErrorInjector
from workplace_agent.mocks.figma import FigmaMock
from workplace_agent.mocks.jira import JiraMock
from workplace_agent.mocks.registry import build_default_mocks
from workplace_agent.mocks.slack import SlackMock
from workplace_agent.storage.json_store import InMemoryStorage
from workplace_agent.tools.calendar import CalendarToolset
from workplace_agent.tools.email import EmailToolset
from workplace_agent.tools.figma import FigmaToolset
from workplace_agent.tools.jira import JiraToolset
from workplace_agent.tools.slack import SlackToolset
from workplace_agent.utils.time import FrozenClock


@pytest.fixture
def broken_kwargs(frozen_now):
    storage = InMemoryStorage()
    return {
        "storage": storage,
        "injector": ErrorInjector(mode=ErrorMode.NOT_FOUND),
        "clock": FrozenClock(frozen_now),
        "id_factory": SequentialIdFactory(),
    }


def _as_err(raw: str, expected_op: str) -> dict:
    data = json.loads(raw)
    assert data["ok"] is False
    assert data["operation"] == expected_op
    return data


async def test_slack_send_error_path(broken_kwargs) -> None:
    toolset = SlackToolset(SlackMock(**broken_kwargs), sender="alice@example.com")
    send = toolset.as_tools()[0]
    _as_err(
        await send.ainvoke({"channel": "#engineering", "text": "hi"}),
        "slack.send_message",
    )


async def test_slack_list_error_path(broken_kwargs) -> None:
    toolset = SlackToolset(SlackMock(**broken_kwargs), sender="alice@example.com")
    listing = toolset.as_tools()[1]
    _as_err(await listing.ainvoke({}), "slack.list_channels")


async def test_slack_search_error_path(broken_kwargs) -> None:
    toolset = SlackToolset(SlackMock(**broken_kwargs), sender="alice@example.com")
    search = toolset.as_tools()[2]
    _as_err(await search.ainvoke({"query": "hi"}), "slack.search_messages")


async def test_calendar_create_error_path(broken_kwargs, frozen_now) -> None:
    toolset = CalendarToolset(CalendarMock(**broken_kwargs))
    create, _list, _find = toolset.as_tools()
    _as_err(
        await create.ainvoke(
            {
                "summary": "x",
                "start": frozen_now.isoformat(),
                "end": (frozen_now + timedelta(hours=1)).isoformat(),
            }
        ),
        "calendar.create_event",
    )


async def test_calendar_list_error_path(broken_kwargs, frozen_now) -> None:
    toolset = CalendarToolset(CalendarMock(**broken_kwargs))
    _, listing, _ = toolset.as_tools()
    _as_err(
        await listing.ainvoke(
            {
                "time_min": frozen_now.isoformat(),
                "time_max": (frozen_now + timedelta(days=1)).isoformat(),
            }
        ),
        "calendar.list_events",
    )


async def test_calendar_find_slot_error_path(broken_kwargs, frozen_now) -> None:
    toolset = CalendarToolset(CalendarMock(**broken_kwargs))
    _, _, find = toolset.as_tools()
    _as_err(
        await find.ainvoke(
            {
                "time_min": frozen_now.isoformat(),
                "time_max": (frozen_now + timedelta(days=1)).isoformat(),
                "duration_minutes": 30,
            }
        ),
        "calendar.find_free_slot",
    )


async def test_jira_tools_error_paths(broken_kwargs) -> None:
    toolset = JiraToolset(JiraMock(**broken_kwargs), current_user="alice@example.com")
    create, get, trans = toolset.as_tools()
    _as_err(await create.ainvoke({"project": "ENG", "summary": "x"}), "jira.create_issue")
    _as_err(await get.ainvoke({"key": "ENG-1"}), "jira.get_issue")
    _as_err(
        await trans.ainvoke({"key": "ENG-1", "to_status": "Done"}),
        "jira.transition_issue",
    )


async def test_figma_tools_error_paths(broken_kwargs) -> None:
    toolset = FigmaToolset(FigmaMock(**broken_kwargs), current_user="alice@example.com")
    get, add, listing = toolset.as_tools()
    _as_err(await get.ainvoke({"file_key": "abc123"}), "figma.get_file_info")
    _as_err(
        await add.ainvoke({"file_key": "abc123", "message": "hi"}),
        "figma.add_comment",
    )
    _as_err(await listing.ainvoke({"file_key": "abc123"}), "figma.list_comments")


async def test_email_tools_error_paths(broken_kwargs) -> None:
    toolset = EmailToolset(EmailMock(**broken_kwargs), current_user="alice@example.com")
    send, search = toolset.as_tools()
    _as_err(
        await send.ainvoke({"to": ["bob@example.com"], "subject": "s", "body": "b"}),
        "email.send_email",
    )
    _as_err(await search.ainvoke({"query": "x"}), "email.search_email")


async def test_build_default_mocks_without_injector_override(tmp_path) -> None:
    s = Settings(data_dir=tmp_path / "d", openai_api_key="test", _env_file=None)
    mocks = build_default_mocks(s, id_factory=IdFactory())
    await mocks.slack.list_channels()
