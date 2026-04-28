from __future__ import annotations

import json

from pydantic import BaseModel

from workplace_agent.errors import NotFoundError
from workplace_agent.tools.base import format_api_error, serialize


class Payload(BaseModel):
    value: int
    label: str


def test_serialize_pydantic() -> None:
    result = serialize(Payload(value=1, label="x"))
    parsed = json.loads(result)
    assert parsed == {"value": 1, "label": "x"}


def test_serialize_passthrough_string() -> None:
    assert serialize("plain") == "plain"


def test_serialize_dict_and_list() -> None:
    result = serialize({"a": Payload(value=1, label="x")})
    assert json.loads(result) == {"a": {"value": 1, "label": "x"}}


def test_format_api_error_shape() -> None:
    err = NotFoundError("missing", details={"key": "ENG-1"})
    txt = format_api_error(err, operation="jira.get_issue")
    data = json.loads(txt)
    assert data == {
        "ok": False,
        "operation": "jira.get_issue",
        "error": "NotFoundError",
        "status": 404,
        "message": "missing",
        "details": {"key": "ENG-1"},
    }
