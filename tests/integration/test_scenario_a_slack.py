"""Scenario A: simple single-tool action.

Prompt: "Send a message to #engineering: Deployment of v2.4.1 completed
successfully."

Expected behaviour:
1. Agent picks ``slack_send_message``.
2. Calls the mock with the right channel + text.
3. Summarises the action.
"""

from __future__ import annotations

from tests.fakes import FakeAsyncOpenAI, text, tool_call, tool_calls
from workplace_agent.schemas.slack import SearchMessagesRequest


async def test_scenario_a_sends_slack_message(agent_factory, mocks) -> None:
    client = FakeAsyncOpenAI(
        responses=[
            tool_calls(
                tool_call(
                    "slack_send_message",
                    {
                        "channel": "#engineering",
                        "text": "Deployment of v2.4.1 completed successfully.",
                    },
                )
            ),
            text("Posted 'Deployment of v2.4.1 completed successfully.' to #engineering."),
        ]
    )
    agent = agent_factory(client)
    response = await agent.arun(
        "Send a message to #engineering: Deployment of v2.4.1 completed successfully."
    )

    tool_names = [s.name for s in response.steps if s.type == "tool_call"]
    assert tool_names == ["slack_send_message"]
    assert "engineering" in response.reply
    assert "v2.4.1" in response.reply

    search = await mocks.slack.search_messages(SearchMessagesRequest(query="v2.4.1"))
    assert search.messages
    assert "engineering" in search.messages[0].channel
