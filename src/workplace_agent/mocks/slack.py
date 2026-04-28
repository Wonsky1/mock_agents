"""In-process Slack mock.

Persists channels + posted messages via :class:`Storage`, exposes a small
surface that mirrors real Slack responses. Messages sent through this mock
are discoverable by :meth:`search_messages` in subsequent calls. That is
the "stateful" requirement from the assignment.
"""

from __future__ import annotations

from typing import Any

from workplace_agent.config.logging import get_logger
from workplace_agent.errors import NotFoundError, ValidationError
from workplace_agent.mocks.base import MockBackend
from workplace_agent.mocks.seed import slack_seed
from workplace_agent.models.slack import SlackChannel, SlackMessage
from workplace_agent.schemas.slack import (
    ChannelSchema,
    ListChannelsResponse,
    MessageSchema,
    SearchMessagesRequest,
    SearchMessagesResponse,
    SendMessageRequest,
    SendMessageResponse,
)

logger = get_logger(__name__)


class SlackMock(MockBackend):
    collection = "slack"

    # ---- helpers ---------------------------------------------------------

    def _load_state(self) -> dict[str, Any]:
        data = self._read()
        if not data:
            data = slack_seed()
            self._write(data)
        data.setdefault("channels", [])
        data.setdefault("messages", [])
        return data

    def _resolve_channel(self, raw: str, channels: list[dict[str, Any]]) -> dict[str, Any]:
        """Accept either ``C01234567``, ``#engineering`` or ``engineering``."""
        needle = raw.strip().lstrip("#").lower()
        for ch in channels:
            if ch["id"].lower() == needle or ch["name"].lower() == needle:
                return ch
        raise NotFoundError(
            f"Slack channel '{raw}' not found.",
            details={"channel": raw, "available": [c["name"] for c in channels]},
        )

    # ---- endpoints -------------------------------------------------------

    async def send_message(
        self, request: SendMessageRequest, *, user: str = "workplace-agent"
    ) -> SendMessageResponse:
        await self._injector.maybe_fail(operation="slack.send_message")
        state = self._load_state()
        channel = self._resolve_channel(request.channel, state["channels"])

        ts = f"{self._clock.now().timestamp():.6f}"
        msg = SlackMessage(
            ts=ts,
            channel_id=channel["id"],
            channel_name=channel["name"],
            text=request.text,
            user=user,
        )
        state["messages"].append(msg.model_dump(mode="json"))
        self._write(state)

        logger.info(
            "mock.slack.send_message",
            channel=channel["name"],
            ts=ts,
            user=user,
        )
        return SendMessageResponse(channel=channel["id"], ts=ts)

    async def list_channels(self) -> ListChannelsResponse:
        await self._injector.maybe_fail(operation="slack.list_channels")
        state = self._load_state()
        channels = [ChannelSchema.model_validate(c) for c in state["channels"]]
        return ListChannelsResponse(channels=channels)

    async def search_messages(self, request: SearchMessagesRequest) -> SearchMessagesResponse:
        await self._injector.maybe_fail(operation="slack.search_messages")
        state = self._load_state()
        needle = request.query.lower().strip()
        if not needle:
            raise ValidationError("query must be a non-empty string")

        raw = state["messages"]
        results: list[MessageSchema] = []
        for m in raw:
            if needle not in m["text"].lower():
                continue
            if request.channel is not None:
                wanted = request.channel.lstrip("#").lower()
                if m["channel_name"].lower() != wanted and m["channel_id"].lower() != wanted:
                    continue
            results.append(
                MessageSchema(
                    ts=m["ts"],
                    text=m["text"],
                    user=m["user"],
                    channel=f"#{m['channel_name']}",
                )
            )
        return SearchMessagesResponse(messages=results[: request.limit])

    # ---- test helpers ----------------------------------------------------

    def known_channels(self) -> list[SlackChannel]:
        state = self._load_state()
        return [SlackChannel.model_validate(c) for c in state["channels"]]
