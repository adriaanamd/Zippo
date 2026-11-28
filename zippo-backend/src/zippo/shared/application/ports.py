"""Cross-cutting hexagonal outbound ports (Clock, IdGenerator, EventBus, UnitOfWork)."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import datetime
from typing import Protocol
from uuid import UUID

from zippo.shared.application.events import DomainEvent

EventHandler = Callable[[DomainEvent], Awaitable[None]]


class Clock(Protocol):
    """Port for obtaining the current UTC timestamp."""

    def now(self) -> datetime: ...


class IdGenerator(Protocol):
    """Port for generating UUIDv7 identifiers."""

    def next_id(self) -> UUID: ...


class EventPublisher(Protocol):
    """Port for publishing domain events across module boundaries."""

    async def publish(self, event: DomainEvent) -> None: ...

    async def publish_many(self, events: list[DomainEvent]) -> None: ...


class UnitOfWork(Protocol):
    """Port for transactional commit/rollback boundaries."""

    async def commit(self) -> None: ...

    async def rollback(self) -> None: ...
