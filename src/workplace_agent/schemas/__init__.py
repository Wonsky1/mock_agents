"""API-shape Pydantic schemas.

These DTOs mirror what the real provider APIs would return (simplified but
internally consistent). Domain objects live in ``workplace_agent.models``; we
convert between the two in the mock layer so the wire format stays
independent of storage.
"""

from workplace_agent.schemas.calendar import CreateEventRequest as CreateEventRequest
from workplace_agent.schemas.calendar import CreateEventResponse as CreateEventResponse
from workplace_agent.schemas.calendar import EventSchema as EventSchema
from workplace_agent.schemas.calendar import FindFreeSlotRequest as FindFreeSlotRequest
from workplace_agent.schemas.calendar import FindFreeSlotResponse as FindFreeSlotResponse
from workplace_agent.schemas.calendar import FreeSlotSchema as FreeSlotSchema
from workplace_agent.schemas.calendar import ListEventsRequest as ListEventsRequest
from workplace_agent.schemas.calendar import ListEventsResponse as ListEventsResponse
from workplace_agent.schemas.common import OkResponse as OkResponse
from workplace_agent.schemas.email import EmailSchema as EmailSchema
from workplace_agent.schemas.email import SearchEmailRequest as SearchEmailRequest
from workplace_agent.schemas.email import SearchEmailResponse as SearchEmailResponse
from workplace_agent.schemas.email import SendEmailRequest as SendEmailRequest
from workplace_agent.schemas.email import SendEmailResponse as SendEmailResponse
from workplace_agent.schemas.figma import AddCommentRequest as AddCommentRequest
from workplace_agent.schemas.figma import AddCommentResponse as AddCommentResponse
from workplace_agent.schemas.figma import FigmaCommentSchema as FigmaCommentSchema
from workplace_agent.schemas.figma import FigmaFileSchema as FigmaFileSchema
from workplace_agent.schemas.figma import GetFileInfoRequest as GetFileInfoRequest
from workplace_agent.schemas.figma import GetFileInfoResponse as GetFileInfoResponse
from workplace_agent.schemas.figma import ListCommentsRequest as ListCommentsRequest
from workplace_agent.schemas.figma import ListCommentsResponse as ListCommentsResponse
from workplace_agent.schemas.jira import CreateIssueRequest as CreateIssueRequest
from workplace_agent.schemas.jira import CreateIssueResponse as CreateIssueResponse
from workplace_agent.schemas.jira import GetIssueRequest as GetIssueRequest
from workplace_agent.schemas.jira import GetIssueResponse as GetIssueResponse
from workplace_agent.schemas.jira import IssueSchema as IssueSchema
from workplace_agent.schemas.jira import TransitionIssueRequest as TransitionIssueRequest
from workplace_agent.schemas.jira import TransitionIssueResponse as TransitionIssueResponse
from workplace_agent.schemas.slack import ChannelSchema as ChannelSchema
from workplace_agent.schemas.slack import ListChannelsResponse as ListChannelsResponse
from workplace_agent.schemas.slack import MessageSchema as MessageSchema
from workplace_agent.schemas.slack import SearchMessagesRequest as SearchMessagesRequest
from workplace_agent.schemas.slack import SearchMessagesResponse as SearchMessagesResponse
from workplace_agent.schemas.slack import SendMessageRequest as SendMessageRequest
from workplace_agent.schemas.slack import SendMessageResponse as SendMessageResponse
