"""Email mock: sender-authenticated send + full-text search."""

from __future__ import annotations

from typing import Any

from workplace_agent.config.logging import get_logger
from workplace_agent.mocks.base import MockBackend
from workplace_agent.mocks.seed import email_seed
from workplace_agent.models.email import EmailMessage
from workplace_agent.schemas.email import (
    EmailSchema,
    SearchEmailRequest,
    SearchEmailResponse,
    SendEmailRequest,
    SendEmailResponse,
)

logger = get_logger(__name__)


class EmailMock(MockBackend):
    collection = "email"

    def _state(self) -> dict[str, Any]:
        data = self._read()
        if not data:
            data = email_seed()
            self._write(data)
        data.setdefault("counters", {"id": 1})
        data.setdefault("emails", [])
        return data

    async def send_email(self, request: SendEmailRequest, *, sender: str) -> SendEmailResponse:
        await self._injector.maybe_fail(operation="email.send_email")
        state = self._state()
        counter = int(state["counters"].get("id", 1))
        state["counters"]["id"] = counter + 1

        email = EmailMessage(
            id=f"eml_{counter:06d}",
            subject=request.subject,
            body=request.body,
            sender=sender,
            recipients=request.to,
            cc=request.cc,
            sent_at=self._clock.now(),
        )
        state["emails"].append(email.model_dump(mode="json"))
        self._write(state)

        logger.info("mock.email.send", id=email.id, to=request.to, subject=request.subject)
        return SendEmailResponse(email=EmailSchema.model_validate(email.model_dump()))

    async def search_email(self, request: SearchEmailRequest) -> SearchEmailResponse:
        await self._injector.maybe_fail(operation="email.search_email")
        state = self._state()
        needle = request.query.lower().strip()
        emails = [EmailMessage.model_validate(e) for e in state["emails"]]

        results = [e for e in emails if needle in e.subject.lower() or needle in e.body.lower()]
        results.sort(key=lambda e: e.sent_at, reverse=True)
        return SearchEmailResponse(
            emails=[EmailSchema.model_validate(e.model_dump()) for e in results[: request.limit]]
        )
