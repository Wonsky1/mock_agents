from __future__ import annotations

import pytest

from workplace_agent.config.settings import ErrorMode
from workplace_agent.errors import NotFoundError, RateLimitError, ValidationError
from workplace_agent.mocks.errors import ErrorInjector
from workplace_agent.mocks.slack import SlackMock
from workplace_agent.schemas.slack import (
    SearchMessagesRequest,
    SendMessageRequest,
)


class TestListChannels:
    async def test_seeded_channels(self, mocks) -> None:
        resp = await mocks.slack.list_channels()
        names = {c.name for c in resp.channels}
        assert {"engineering", "design", "backend-team"}.issubset(names)


class TestSendMessage:
    async def test_send_by_hash_name(self, mocks) -> None:
        resp = await mocks.slack.send_message(
            SendMessageRequest(channel="#engineering", text="hello")
        )
        assert resp.ok is True
        assert resp.channel.startswith("C")
        assert resp.ts

    async def test_send_by_id(self, mocks) -> None:
        resp = await mocks.slack.send_message(SendMessageRequest(channel="C0ENG001", text="hello"))
        assert resp.channel == "C0ENG001"

    async def test_send_by_bare_name(self, mocks) -> None:
        resp = await mocks.slack.send_message(SendMessageRequest(channel="design", text="hi"))
        assert resp.channel == "C0DES001"

    async def test_unknown_channel_raises(self, mocks) -> None:
        with pytest.raises(NotFoundError):
            await mocks.slack.send_message(SendMessageRequest(channel="#nope", text="hi"))

    async def test_message_persisted(self, mocks) -> None:
        await mocks.slack.send_message(
            SendMessageRequest(channel="engineering", text="Deploy v2.4.1 done")
        )
        results = await mocks.slack.search_messages(SearchMessagesRequest(query="deploy"))
        assert results.messages
        assert "Deploy v2.4.1 done" in results.messages[0].text


class TestSearchMessages:
    async def test_empty_initially(self, mocks) -> None:
        res = await mocks.slack.search_messages(SearchMessagesRequest(query="anything"))
        assert res.messages == []

    async def test_channel_filter(self, mocks) -> None:
        await mocks.slack.send_message(SendMessageRequest(channel="engineering", text="hi team"))
        await mocks.slack.send_message(SendMessageRequest(channel="design", text="hi team"))
        res = await mocks.slack.search_messages(
            SearchMessagesRequest(query="hi", channel="#engineering")
        )
        assert all(m.channel == "#engineering" for m in res.messages)

    async def test_limit_respected(self, mocks) -> None:
        for i in range(5):
            await mocks.slack.send_message(
                SendMessageRequest(channel="engineering", text=f"hi {i}")
            )
        res = await mocks.slack.search_messages(SearchMessagesRequest(query="hi", limit=3))
        assert len(res.messages) == 3


class TestErrorInjection:
    async def test_rate_limit_mode(self, settings, storage, clock, id_factory) -> None:
        injector = ErrorInjector(mode=ErrorMode.RATE_LIMIT)
        mock = SlackMock(storage=storage, injector=injector, clock=clock, id_factory=id_factory)
        with pytest.raises(RateLimitError):
            await mock.list_channels()


class TestValidation:
    def test_empty_text_rejected_by_schema(self) -> None:
        with pytest.raises(ValueError):
            SendMessageRequest(channel="#engineering", text="")

    async def test_whitespace_query_rejected(self, mocks) -> None:
        with pytest.raises(ValidationError):
            await mocks.slack.search_messages(SearchMessagesRequest(query="   "))
