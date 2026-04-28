"""Scenario D: ambiguous prompt, agent asks for clarification.

Prompt: "Send an update."

Expected behaviour: agent does NOT invent a channel / recipient; it responds
in natural language asking *what*, *where*, and *when*.
"""

from __future__ import annotations

from tests.fakes import FakeAsyncOpenAI, text


async def test_scenario_d_requests_clarification(agent_factory) -> None:
    client = FakeAsyncOpenAI(
        responses=[
            text(
                "Happy to help. Which channel or person should I send "
                "the update to, and what should it say?"
            )
        ]
    )
    agent = agent_factory(client)
    response = await agent.arun("Send an update.")

    tool_calls_made = [s for s in response.steps if s.type == "tool_call"]
    assert tool_calls_made == []

    assert "?" in response.reply
