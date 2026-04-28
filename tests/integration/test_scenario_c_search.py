"""Scenario C: search and aggregation.

Prompt: "Show me all my calendar events this week and find a free 2-hour
slot for a meeting."

Expected behaviour:
1. ``calendar_list_events`` (this week, for alice).
2. ``calendar_find_free_slot`` (2 hours).
3. Readable summary to the user.
"""

from __future__ import annotations

from datetime import timedelta

from tests.fakes import FakeAsyncOpenAI, text, tool_call, tool_calls


async def test_scenario_c_search_and_aggregate(agent_factory, frozen_now) -> None:
    monday = frozen_now - timedelta(days=frozen_now.weekday())
    monday = monday.replace(hour=0, minute=0, second=0, microsecond=0)
    sunday = monday + timedelta(days=7)

    client = FakeAsyncOpenAI(
        responses=[
            tool_calls(
                tool_call(
                    "calendar_list_events",
                    {
                        "time_min": monday.isoformat(),
                        "time_max": sunday.isoformat(),
                        "attendee": "alice@example.com",
                    },
                )
            ),
            tool_calls(
                tool_call(
                    "calendar_find_free_slot",
                    {
                        "time_min": monday.isoformat(),
                        "time_max": sunday.isoformat(),
                        "duration_minutes": 120,
                        "attendees": ["alice@example.com"],
                    },
                )
            ),
            text(
                "You have three events this week: Week kickoff, 1:1 "
                "with manager, Design review. A free 2-hour slot is "
                "available Monday afternoon."
            ),
        ]
    )
    agent = agent_factory(client)
    response = await agent.arun(
        "Show me all my calendar events this week and find a free 2-hour slot for a meeting."
    )

    step_names = [s.name for s in response.steps if s.type == "tool_call"]
    assert step_names == ["calendar_list_events", "calendar_find_free_slot"]
    assert "free 2-hour slot" in response.reply.lower() or "2-hour" in response.reply
