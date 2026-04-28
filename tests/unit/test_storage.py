from __future__ import annotations

from pathlib import Path

import pytest

from workplace_agent.storage.json_store import InMemoryStorage, JsonStorage


class TestInMemoryStorage:
    def test_round_trip(self) -> None:
        s = InMemoryStorage()
        s.save("col", {"a": 1})
        assert s.load("col") == {"a": 1}

    def test_deepcopy_isolation(self) -> None:
        s = InMemoryStorage()
        data = {"items": [{"id": 1}]}
        s.save("x", data)
        loaded = s.load("x")
        loaded["items"].append({"id": 2})
        assert s.load("x") == {"items": [{"id": 1}]}

    def test_missing_collection(self) -> None:
        assert InMemoryStorage().load("nope") == {}

    def test_clear(self) -> None:
        s = InMemoryStorage()
        s.save("x", {"v": 1})
        s.clear()
        assert s.load("x") == {}


class TestJsonStorage:
    def test_persists_to_disk(self, tmp_path: Path) -> None:
        s = JsonStorage(root=tmp_path)
        s.save("foo", {"k": "v"})
        file = tmp_path / "foo.json"
        assert file.exists()
        loaded = JsonStorage(root=tmp_path).load("foo")
        assert loaded == {"k": "v"}

    def test_missing_file(self, tmp_path: Path) -> None:
        s = JsonStorage(root=tmp_path)
        assert s.load("missing") == {}

    def test_invalid_json_returns_empty(self, tmp_path: Path) -> None:
        (tmp_path / "broken.json").write_text("not json{")
        assert JsonStorage(root=tmp_path).load("broken") == {}

    def test_invalid_shape_returns_empty(self, tmp_path: Path) -> None:
        (tmp_path / "x.json").write_text("[1, 2, 3]")
        assert JsonStorage(root=tmp_path).load("x") == {}

    def test_clear_removes_json(self, tmp_path: Path) -> None:
        s = JsonStorage(root=tmp_path)
        s.save("a", {"v": 1})
        s.save("b", {"v": 2})
        s.clear()
        assert list(tmp_path.glob("*.json")) == []

    def test_sanitises_collection_name(self, tmp_path: Path) -> None:
        s = JsonStorage(root=tmp_path)
        s.save("a/b", {"v": 1})
        assert (tmp_path / "a_b.json").exists()

    @pytest.mark.parametrize("payload", [{"nested": {"deep": [1, 2]}}, {}])
    def test_roundtrip_various(self, tmp_path: Path, payload: dict[str, object]) -> None:
        s = JsonStorage(root=tmp_path)
        s.save("x", payload)
        assert s.load("x") == payload
