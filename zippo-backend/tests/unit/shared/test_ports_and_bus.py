"""Unit tests for domain event bus, clock, and pagination primitives."""

from datetime import UTC, datetime

import pytest

from zippo.shared.application.events import DomainEvent
from zippo.shared.application.pagination import Page, PageRequest
from zippo.shared.infrastructure.in_memory_bus import InMemoryEventBus
from zippo.shared.infrastructure.system_clock import FixedClock, SystemClock, Uuid7Generator


def test_pagination_calculations() -> None:
    req = PageRequest(page=2, page_size=15)
    assert req.offset == 15
    page = Page(items=["a", "b"], total=31, page=2, page_size=15)
    assert page.total_pages == 3


def test_clock_and_id_generator() -> None:
    clock = FixedClock(datetime(2026, 11, 28, 12, 0, tzinfo=UTC))
    t0 = clock.now()
    clock.advance(45)
    assert (clock.now() - t0).total_seconds() == 45
    assert SystemClock().now().tzinfo is not None
    assert Uuid7Generator().next_id().version == 7


@pytest.mark.asyncio
async def test_in_memory_event_bus_routes_to_subscribers() -> None:
    bus = InMemoryEventBus()
    seen: list[str] = []

    async def on_order_placed(event: DomainEvent) -> None:
        seen.append(f"specific:{event.event_type}")

    async def on_any(event: DomainEvent) -> None:
        seen.append(f"all:{event.event_type}")

    bus.subscribe("order.placed", on_order_placed)
    bus.subscribe_all(on_any)

    await bus.publish(DomainEvent(event_type="order.placed"))
    assert seen == ["specific:order.placed", "all:order.placed"]
    assert len(bus.published) == 1
