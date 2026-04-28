"""Common scaffolding for mock backends.

Every mock:

* holds a reference to a :class:`Storage` and an :class:`ErrorInjector`,
* reads/writes its own named collection,
* uses a :class:`Clock` to generate timestamps deterministically in tests.
"""

from __future__ import annotations

import uuid
from typing import Any

from workplace_agent.mocks.errors import ErrorInjector
from workplace_agent.storage.base import Storage
from workplace_agent.utils.time import Clock, SystemClock


class MockBackend:
    """Base class holding the shared dependencies."""

    collection: str = ""

    def __init__(
        self,
        *,
        storage: Storage,
        injector: ErrorInjector,
        clock: Clock | None = None,
        id_factory: IdFactory | None = None,
    ) -> None:
        if not self.collection:
            raise ValueError(f"{type(self).__name__} must define `collection`")
        self._storage = storage
        self._injector = injector
        self._clock = clock or SystemClock()
        self._ids = id_factory or IdFactory()

    # ---- helpers for subclasses -----------------------------------------

    def _read(self) -> dict[str, Any]:
        return self._storage.load(self.collection)

    def _write(self, data: dict[str, Any]) -> None:
        self._storage.save(self.collection, data)


class IdFactory:
    """Abstracted id generator so tests can inject a deterministic sequence."""

    def new(self, prefix: str = "") -> str:
        return f"{prefix}{uuid.uuid4().hex[:12]}"


class SequentialIdFactory(IdFactory):
    """Deterministic id factory for tests."""

    def __init__(self, start: int = 1) -> None:
        self._counter = start

    def new(self, prefix: str = "") -> str:
        value = f"{prefix}{self._counter:08d}"
        self._counter += 1
        return value
