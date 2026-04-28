"""Concrete storage implementations.

* :class:`InMemoryStorage`: simple dict store, used in tests.
* :class:`JsonStorage`: backed by one JSON file per collection on disk.

Both implementations deep-copy on every read/write so callers can freely
mutate the returned dictionaries without corrupting persisted state.
"""

from __future__ import annotations

import contextlib
import copy
import json
import threading
from pathlib import Path
from typing import Any

from workplace_agent.config.logging import get_logger
from workplace_agent.storage.base import Storage

logger = get_logger(__name__)


class InMemoryStorage(Storage):
    """Pure dict-in-RAM storage, thread-safe for basic operations."""

    def __init__(self) -> None:
        self._data: dict[str, dict[str, Any]] = {}
        self._lock = threading.RLock()

    def load(self, collection: str) -> dict[str, Any]:
        with self._lock:
            return copy.deepcopy(self._data.get(collection, {}))

    def save(self, collection: str, data: dict[str, Any]) -> None:
        with self._lock:
            self._data[collection] = copy.deepcopy(data)

    def clear(self) -> None:
        with self._lock:
            self._data.clear()


class JsonStorage(Storage):
    """JSON-file-per-collection storage."""

    def __init__(self, root: Path) -> None:
        self._root = root
        self._root.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()

    def _path(self, collection: str) -> Path:
        safe = collection.replace("/", "_")
        return self._root / f"{safe}.json"

    def load(self, collection: str) -> dict[str, Any]:
        path = self._path(collection)
        with self._lock:
            if not path.exists():
                return {}
            try:
                with path.open("r", encoding="utf-8") as fh:
                    raw = json.load(fh)
            except (OSError, json.JSONDecodeError) as exc:
                logger.warning(
                    "storage.load_failed",
                    collection=collection,
                    path=str(path),
                    error=str(exc),
                )
                return {}
            if not isinstance(raw, dict):
                logger.warning(
                    "storage.invalid_shape",
                    collection=collection,
                    type=type(raw).__name__,
                )
                return {}
            return copy.deepcopy(raw)

    def save(self, collection: str, data: dict[str, Any]) -> None:
        path = self._path(collection)
        with self._lock:
            tmp = path.with_suffix(".json.tmp")
            with tmp.open("w", encoding="utf-8") as fh:
                json.dump(data, fh, ensure_ascii=False, indent=2, default=str)
            tmp.replace(path)

    def clear(self) -> None:
        with self._lock:
            for path in self._root.glob("*.json"):
                with contextlib.suppress(OSError):  # pragma: no cover - best-effort
                    path.unlink()
