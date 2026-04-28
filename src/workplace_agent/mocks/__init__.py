"""Mock API backends.

Each backend behaves like a tiny in-process version of the real vendor API:
* state is persisted between calls,
* payloads are validated via Pydantic schemas,
* failures can be injected via :class:`ErrorInjector`.
"""

from workplace_agent.mocks.calendar import CalendarMock as CalendarMock
from workplace_agent.mocks.email import EmailMock as EmailMock
from workplace_agent.mocks.errors import ErrorInjector as ErrorInjector
from workplace_agent.mocks.figma import FigmaMock as FigmaMock
from workplace_agent.mocks.jira import JiraMock as JiraMock
from workplace_agent.mocks.registry import MockRegistry as MockRegistry
from workplace_agent.mocks.registry import build_default_mocks as build_default_mocks
from workplace_agent.mocks.slack import SlackMock as SlackMock
