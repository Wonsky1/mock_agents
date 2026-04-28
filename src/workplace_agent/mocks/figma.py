"""Figma mock: file metadata + threaded comments."""

from __future__ import annotations

from typing import Any, cast

from workplace_agent.config.logging import get_logger
from workplace_agent.errors import NotFoundError
from workplace_agent.mocks.base import MockBackend
from workplace_agent.mocks.seed import figma_seed
from workplace_agent.models.figma import FigmaComment, FigmaFile
from workplace_agent.schemas.figma import (
    AddCommentRequest,
    AddCommentResponse,
    FigmaCommentSchema,
    FigmaFileSchema,
    GetFileInfoRequest,
    GetFileInfoResponse,
    ListCommentsRequest,
    ListCommentsResponse,
)

logger = get_logger(__name__)


class FigmaMock(MockBackend):
    collection = "figma"

    def _state(self) -> dict[str, Any]:
        data = self._read()
        if not data:
            data = figma_seed()
            self._write(data)
        data.setdefault("files", [])
        data.setdefault("comments", [])
        return data

    def _file(self, state: dict[str, Any], key: str) -> dict[str, Any]:
        for f in state["files"]:
            if f["key"] == key:
                return cast(dict[str, Any], f)
        raise NotFoundError(f"Figma file {key!r} not found", details={"key": key})

    async def get_file_info(self, request: GetFileInfoRequest) -> GetFileInfoResponse:
        await self._injector.maybe_fail(operation="figma.get_file_info")
        state = self._state()
        file = self._file(state, request.file_key)
        return GetFileInfoResponse(file=FigmaFileSchema.model_validate(file))

    async def add_comment(
        self, request: AddCommentRequest, *, user: str = "workplace-agent"
    ) -> AddCommentResponse:
        await self._injector.maybe_fail(operation="figma.add_comment")
        state = self._state()
        self._file(state, request.file_key)

        comment = FigmaComment(
            id=self._ids.new(prefix="cmt_"),
            file_key=request.file_key,
            message=request.message,
            user=user,
            created_at=self._clock.now(),
        )
        state["comments"].append(comment.model_dump(mode="json"))
        self._write(state)

        logger.info("mock.figma.add_comment", file=request.file_key, id=comment.id)
        return AddCommentResponse(comment=FigmaCommentSchema.model_validate(comment.model_dump()))

    async def list_comments(self, request: ListCommentsRequest) -> ListCommentsResponse:
        await self._injector.maybe_fail(operation="figma.list_comments")
        state = self._state()
        self._file(state, request.file_key)

        comments = [FigmaComment.model_validate(c) for c in state["comments"]]
        filtered = [
            c
            for c in comments
            if c.file_key == request.file_key and (request.include_resolved or not c.resolved)
        ]
        filtered.sort(key=lambda c: c.created_at)
        return ListCommentsResponse(
            comments=[FigmaCommentSchema.model_validate(c.model_dump()) for c in filtered]
        )

    # helper for tests / CLI
    def known_files(self) -> list[FigmaFile]:
        return [FigmaFile.model_validate(f) for f in self._state()["files"]]
