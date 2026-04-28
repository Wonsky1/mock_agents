"""Tool registry: DI container for agent tools."""

from __future__ import annotations

from dataclasses import dataclass, field

from workplace_agent.config.settings import Settings
from workplace_agent.mocks.registry import MockRegistry
from workplace_agent.tools.base import Tool
from workplace_agent.tools.calendar import CalendarToolset
from workplace_agent.tools.email import EmailToolset
from workplace_agent.tools.figma import FigmaToolset
from workplace_agent.tools.jira import JiraToolset
from workplace_agent.tools.slack import SlackToolset


@dataclass(slots=True)
class ToolRegistry:
    """Flat collection of agent-facing tools + convenience accessors."""

    slack: SlackToolset
    calendar: CalendarToolset
    jira: JiraToolset
    figma: FigmaToolset
    email: EmailToolset

    _cached: list[Tool] = field(default_factory=list, init=False, repr=False)

    def all(self) -> list[Tool]:
        """Return every tool as a flat list (cached)."""
        if not self._cached:
            tools: list[Tool] = []
            tools.extend(self.slack.as_tools())
            tools.extend(self.calendar.as_tools())
            tools.extend(self.jira.as_tools())
            tools.extend(self.figma.as_tools())
            tools.extend(self.email.as_tools())
            self._cached = tools
        return list(self._cached)

    def by_name(self) -> dict[str, Tool]:
        return {t.name: t for t in self.all()}


def build_default_tools(settings: Settings, mocks: MockRegistry) -> ToolRegistry:
    """Build the tool registry from a :class:`MockRegistry`."""
    return ToolRegistry(
        slack=SlackToolset(mocks.slack, sender=settings.agent_current_user),
        calendar=CalendarToolset(mocks.calendar),
        jira=JiraToolset(mocks.jira, current_user=settings.agent_current_user),
        figma=FigmaToolset(mocks.figma, current_user=settings.agent_current_user),
        email=EmailToolset(mocks.email, current_user=settings.agent_current_user),
    )
