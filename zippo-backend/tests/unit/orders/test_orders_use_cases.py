"""Unit tests for OrderService (idempotency, COD phone check, vendor & rider lifecycle)."""

from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest

from core_api.modules.catalog.domain.models import Product, Vendor
from mobility_api.modules.dispatch.domain.models import DeliveryAssignment, Rider
from core_api.modules.identity.domain.models import User
from core_api.modules.orders.application.use_cases import DefaultCodRiskChecker, OrderService
from core_api.modules.orders.domain.models import DeliveryProof, Order, OrderEvent, PayerMode
from zippo_shared.domain.enums import OrderStatus
from zippo_shared.domain.exceptions import ForbiddenError, ValidationError
from zippo_shared.domain.value_objects import GeoPoint, Money
from zippo_shared.infrastructure.in_memory_bus import InMemoryEventBus
from zippo_shared.infrastructure.system_clock import FixedClock, Uuid7Generator


class _MemOrderRepo:
    def __init__(self) -> None:
        self._items: dict[UUID, Order] = {}

    async def get_by_id(self, order_id: UUID) -> Order | None:
        return self._items.get(order_id)

    async def get_by_idempotency_key(self, key: str) -> Order | None:
        return next((o for o in self._items.values() if o.idempotency_key == key), None)

    async def list_by_buyer(self, buyer_id: UUID) -> list[Order]:
        return [o for o in self._items.values() if o.buyer_id == buyer_id]

    async def list_by_vendor(self, vendor_id: UUID) -> list[Order]:
        return [o for o in self._items.values() if o.vendor_id == vendor_id]

    async def list_all(self) -> list[Order]:
        return list(self._items.values())

    async def save(self, order: Order) -> None:
        self._items[order.id] = order

    async def append_event(self, event: OrderEvent) -> None:
        pass


class _MemProofRepo:
    def __init__(self) -> None:
        self._items: dict[UUID, DeliveryProof] = {}

    async def get_by_order(self, order_id: UUID) -> DeliveryProof | None:
        return self._items.get(order_id)

    async def save(self, proof: DeliveryProof) -> None:
        self._items[proof.order_id] = proof


class _MemUserRepo:
    def __init__(self, users: list[User]) -> None:
        self._items = {u.id: u for u in users}

    async def get_by_id(self, user_id: UUID) -> User | None:
        return self._items.get(user_id)

    async def get_by_email(self, email: str) -> User | None:
        return None

    async def save(self, user: User) -> None:
        self._items[user.id] = user


class _MemVendorRepo:
    def __init__(self, vendor: Vendor) -> None:
        self._v = vendor

    async def get_by_id(self, vendor_id: UUID) -> Vendor | None:
        return self._v if vendor_id == self._v.id else None

    async def get_by_owner(self, owner_user_id: UUID) -> Vendor | None:
        return self._v if owner_user_id == self._v.owner_user_id else None

    async def list_all(self) -> list[Vendor]:
        return [self._v]

    async def save(self, vendor: Vendor) -> None:
        self._v = vendor


class _MemProductRepo:
    def __init__(self, product: Product) -> None:
        self._p = product

    async def get_by_id(self, product_id: UUID) -> Product | None:
        return self._p if product_id == self._p.id else None

    async def list_by_vendor(self, vendor_id: UUID) -> list[Product]:
        return [self._p]

    async def list_active_within_budget(self, *, budget_max_centavos: int) -> list[Product]:
        return [self._p]

    async def save(self, product: Product) -> None:
        self._p = product

    async def increment_impressions(self, product_ids: list[UUID]) -> None:
        pass


class _MemRiderRepo:
    def __init__(self, rider: Rider) -> None:
        self._r = rider

    async def get_by_id(self, rider_id: UUID) -> Rider | None:
        return self._r if rider_id == self._r.id else None

    async def get_by_user(self, user_id: UUID) -> Rider | None:
        return self._r if user_id == self._r.user_id else None

    async def list_all(self) -> list[Rider]:
        return [self._r]

    async def save(self, rider: Rider) -> None:
        self._r = rider


class _MemAssignRepo:
    def __init__(self) -> None:
        self._a: DeliveryAssignment | None = None

    async def get_active_for_order(self, order_id: UUID) -> DeliveryAssignment | None:
        if self._a and self._a.order_id == order_id and self._a.status == "active":
            return self._a
        return None

    async def list_active_for_rider(self, rider_id: UUID) -> list[DeliveryAssignment]:
        return [self._a] if self._a else []

    async def count_today_for_rider(self, rider_id: UUID) -> int:
        return 1

    async def save(self, assignment: DeliveryAssignment) -> None:
        self._a = assignment


@pytest.mark.asyncio
async def test_idempotent_cod_order_and_fulfillment_flow() -> None:
    ids = Uuid7Generator()
    now = datetime(2026, 11, 28, 6, 0, tzinfo=UTC)
    buyer = User(
        id=ids.next_id(),
        email="mika@zippo.ph",
        password_hash="h",
        full_name="Mika",
        phone="+639171232048",
        phone_verified=True,
    )
    unverified_buyer = User(
        id=ids.next_id(),
        email="new@zippo.ph",
        password_hash="h",
        full_name="New",
    )
    vendor_owner_id = ids.next_id()
    vendor = Vendor(
        id=ids.next_id(),
        owner_user_id=vendor_owner_id,
        shop_name="Harbor Blooms",
        description="",
        area="East Bajac-Bajac",
        address_line="10 Rizal Ave",
        point=GeoPoint(14.835, 120.283),
    )
    vendor.approve()
    product = Product(
        id=ids.next_id(),
        vendor_id=vendor.id,
        category_name="Flowers",
        name="Blush Bouquet",
        description="",
        price=Money.from_pesos(480),
        lead_time_minutes=30,
        stock_qty=5,
    )
    rider = Rider(id=ids.next_id(), user_id=ids.next_id(), full_name="Kuya Bong")
    rider.verify()
    assign_repo = _MemAssignRepo()
    order_repo = _MemOrderRepo()
    bus = InMemoryEventBus()

    svc = OrderService(
        orders=order_repo,
        proofs=_MemProofRepo(),
        users=_MemUserRepo([buyer, unverified_buyer]),
        vendors=_MemVendorRepo(vendor),
        products=_MemProductRepo(product),
        riders=_MemRiderRepo(rider),
        assignments=assign_repo,
        cod_risk=DefaultCodRiskChecker(),
        clock=FixedClock(now),
        ids=ids,
        events=bus,
    )

    with pytest.raises(ForbiddenError):
        await svc.place_cod_order(
            buyer_id=unverified_buyer.id,
            idempotency_key="k-unverified",
            product_id=product.id,
            quantity=1,
            payer_mode=PayerMode.BUYER_DROPOFF,
            delivery_fee_centavos=6000,
            window_start=now + timedelta(hours=2),
            window_end=now + timedelta(hours=3),
            recipient_name="Alex",
            recipient_address="Olongapo",
            recipient_lat=14.835,
            recipient_lng=120.283,
        )

    with pytest.raises(ValidationError):
        await svc.place_cod_order(
            buyer_id=buyer.id,
            idempotency_key="k-recip",
            product_id=product.id,
            quantity=1,
            payer_mode=PayerMode.RECIPIENT,
            delivery_fee_centavos=6000,
            window_start=now + timedelta(hours=2),
            window_end=now + timedelta(hours=3),
            recipient_name="Alex",
            recipient_address="Olongapo",
            recipient_lat=14.835,
            recipient_lng=120.283,
            recipient_accepted_cod=False,
        )

    order1 = await svc.place_cod_order(
        buyer_id=buyer.id,
        idempotency_key="k-1",
        product_id=product.id,
        quantity=1,
        payer_mode=PayerMode.BUYER_PREPAY,
        delivery_fee_centavos=6000,
        window_start=now + timedelta(hours=2),
        window_end=now + timedelta(hours=3),
        recipient_name="Alex",
        recipient_address="18 Rizal Ave",
        recipient_lat=14.835,
        recipient_lng=120.283,
        gift_message="Happy birthday!",
    )
    order2 = await svc.place_cod_order(
        buyer_id=buyer.id,
        idempotency_key="k-1",
        product_id=product.id,
        quantity=1,
        payer_mode=PayerMode.BUYER_PREPAY,
        delivery_fee_centavos=6000,
        window_start=now + timedelta(hours=2),
        window_end=now + timedelta(hours=3),
        recipient_name="Alex",
        recipient_address="18 Rizal Ave",
        recipient_lat=14.835,
        recipient_lng=120.283,
    )
    assert order1.id == order2.id
    assert order1.total.pesos == 590.0  # 480 + 60 + 15 + 35 prepay

    await svc.vendor_transition(
        owner_user_id=vendor_owner_id,
        order_id=order1.id,
        target_status=OrderStatus.ACCEPTED,
    )
    await svc.vendor_transition(
        owner_user_id=vendor_owner_id,
        order_id=order1.id,
        target_status=OrderStatus.PREPARING,
    )
    await svc.vendor_transition(
        owner_user_id=vendor_owner_id,
        order_id=order1.id,
        target_status=OrderStatus.READY,
    )

    order1.transition(OrderStatus.RIDER_ASSIGNED, actor_id=None, now=now)
    await order_repo.save(order1)
    await assign_repo.save(
        DeliveryAssignment(id=ids.next_id(), order_id=order1.id, rider_id=rider.id, assigned_at=now)
    )

    await svc.rider_pickup(rider_user_id=rider.user_id, order_id=order1.id)
    delivered, proof = await svc.rider_deliver(
        rider_user_id=rider.user_id,
        order_id=order1.id,
        photo_url="https://s3.zippo.ph/pod/99.jpg",
        recipient_code="4829",
    )
    assert delivered.status == OrderStatus.DELIVERED
    assert proof.recipient_code == "4829"
