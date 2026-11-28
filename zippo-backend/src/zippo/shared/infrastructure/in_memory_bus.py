"""In-process async domain event bus adapter."""

from __future__ import annotations

from collections import defaultdict

from zippo.shared.application.events import DomainEvent
from zippo.shared.application.ports import EventHandler


class InMemoryEventBus:
    """Publishes domain events to registered module handlers in order."""

    def __init__(self) -> None:
        self._handlers: dict[str, list[EventHandler]] = defaultdict(list)
        self._wildcard_handlers: list[EventHandler] = []
        self.published: list[DomainEvent] = []

    def subscribe(self, event_type: str, handler: EventHandler) -> None:
        self._handlers[event_type].append(handler)

    def subscribe_all(self, handler: EventHandler) -> None:
        self._wildcard_handlers.append(handler)

    async def publish(self, event: DomainEvent) -> None:
        self.published.append(event)
        for handler in self._handlers.get(event.event_type, []):
            await handler(event)
        for handler in self._wildcard_handlers:
            await handler(event)

    async def publish_many(self, events: list[DomainEvent]) -> None:
        for event in events:
            await self.publish(event)
