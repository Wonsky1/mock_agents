"""Internal domain models: the entities persisted by the mock layer.

Kept separate from :mod:`workplace_agent.schemas` so the storage layer
can evolve independently of the public API surface.
"""

from workplace_agent.models.calendar import CalendarEvent as CalendarEvent
from workplace_agent.models.email import EmailMessage as EmailMessage
from workplace_agent.models.figma import FigmaComment as FigmaComment
from workplace_agent.models.figma import FigmaFile as FigmaFile
from workplace_agent.models.jira import JiraIssue as JiraIssue
from workplace_agent.models.slack import SlackChannel as SlackChannel
from workplace_agent.models.slack import SlackMessage as SlackMessage
