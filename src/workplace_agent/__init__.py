"""Workplace Agent: small ReAct agent over mocked workplace APIs.

The agent runs a hand-rolled Reason+Act loop on top of the OpenAI Python
SDK. Wraps mocked Slack, Google Calendar, Jira, Figma and Gmail backends
behind a small :class:`Tool` abstraction.
"""

from __future__ import annotations

__version__ = "0.1.0"
