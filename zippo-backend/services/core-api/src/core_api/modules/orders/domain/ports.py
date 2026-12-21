"""Orders outbound repository ports."""

from __future__ import annotations

from typing import Protocol
from uuid import UUID

from core_api.modules.orders.domain.models import DeliveryProof, Order, OrderEvent


class OrderRepository(Protocol):
    async def get_by_id(self, order_id: UUID) -> Order | None: ...

    async def get_by_idempotency_key(self, key: str) -> Order | None: ...

    async def list_by_buyer(self, buyer_id: UUID) -> list[Order]: ...

    async def list_by_vendor(self, vendor_id: UUID) -> list[Order]: ...

    async def list_all(self) -> list[Order]: ...

    async def save(self, order: Order) -> None: ...

    async def append_event(self, event: OrderEvent) -> None: ...


class DeliveryProofRepository(Protocol):
    async def get_by_order(self, order_id: UUID) -> DeliveryProof | None: ...

    async def save(self, proof: DeliveryProof) -> None: ...
