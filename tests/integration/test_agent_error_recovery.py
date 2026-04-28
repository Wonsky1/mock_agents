"""End-to-end error recovery: the agent sees an error from a tool and
replies gracefully instead of pretending success.
"""

from __future__ import annotations

import pytest

from tests.fakes import FakeAsyncOpenAI, text, tool_call, tool_calls
from workplace_agent.errors import AgentError


async def test_agent_recovers_from_unknown_channel(agent_factory) -> None:
    client = FakeAsyncOpenAI(
        responses=[
            tool_calls(
                tool_call(
                    "slack_send_message",
                    {"channel": "#does-not-exist", "text": "hi"},
                )
            ),
            tool_calls(tool_call("slack_list_channels", {})),
            text(
                "I couldn't find #does-not-exist. Available channels: "
                "engineering, design, backend-team, general, random. "
                "Which one should I use?"
            ),
        ]
    )
    agent = agent_factory(client)
    response = await agent.arun("Send 'hi' to #does-not-exist")

    tool_names = [s.name for s in response.steps if s.type == "tool_call"]
    assert tool_names == ["slack_send_message", "slack_list_channels"]
    assert "does-not-exist" in response.reply or "Available channels" in response.reply


async def test_agent_empty_prompt_rejected(agent_factory) -> None:
    client = FakeAsyncOpenAI(responses=[])
    agent = agent_factory(client)
    with pytest.raises(AgentError):
        await agent.arun("   ")
