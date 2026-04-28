"""Scenario B: multi-step chained actions.

Prompt: "Create a Jira ticket for the login bug, assign it to me,
then notify #backend-team on Slack."

Expected behaviour:
1. ``jira_create_issue``.
2. ``jira_transition_issue`` (assign to current user).
3. ``slack_send_message`` (notification with the ticket key).
"""

from __future__ import annotations

from tests.fakes import FakeAsyncOpenAI, text, tool_call, tool_calls
from workplace_agent.schemas.jira import GetIssueRequest
from workplace_agent.schemas.slack import SearchMessagesRequest


async def test_scenario_b_chains_three_tools(agent_factory, mocks) -> None:
    client = FakeAsyncOpenAI(
        responses=[
            tool_calls(
                tool_call(
                    "jira_create_issue",
                    {
                        "project": "ENG",
                        "summary": "Login redirect bug",
                        "description": "Users get stuck in a redirect loop after sign-in.",
                        "issue_type": "Bug",
                        "priority": "High",
                    },
                )
            ),
            tool_calls(
                tool_call(
                    "jira_transition_issue",
                    {"key": "ENG-42", "assignee": "alice@example.com"},
                )
            ),
            tool_calls(
                tool_call(
                    "slack_send_message",
                    {
                        "channel": "#backend-team",
                        "text": "Filed ENG-42 for the login bug. Assigned to alice@example.com.",
                    },
                )
            ),
            text("Created ENG-42, assigned to Alice, and notified #backend-team."),
        ]
    )
    agent = agent_factory(client)
    response = await agent.arun(
        "Create a Jira ticket for the login bug, assign it to me, "
        "then notify #backend-team on Slack."
    )

    step_names = [s.name for s in response.steps if s.type == "tool_call"]
    assert step_names == [
        "jira_create_issue",
        "jira_transition_issue",
        "slack_send_message",
    ]

    issue = (await mocks.jira.get_issue(GetIssueRequest(key="ENG-42"))).issue
    assert issue.assignee == "alice@example.com"

    slack = await mocks.slack.search_messages(SearchMessagesRequest(query="ENG-42"))
    assert slack.messages
    assert slack.messages[0].channel == "#backend-team"
