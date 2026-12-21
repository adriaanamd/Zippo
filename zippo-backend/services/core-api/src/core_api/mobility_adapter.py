"""HTTP adapters in core-api for calling mobility-api (zero direct imports)."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from fastapi import Request

from zippo_shared.clients import MobilityHttpClient
from zippo_shared.domain.contracts import DeliveryAssignmentDTO, RiderSummaryDTO, ServiceZoneDTO
from zippo_shared.domain.enums import AssignmentStatus, RiderVerificationStatus
from zippo_shared.domain.value_objects import Money


def _utc(raw: str | datetime) -> datetime:
    dt = raw if isinstance(raw, datetime) else datetime.fromisoformat(raw)
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


def get_mobility_client(request: Request) -> MobilityHttpClient:
    client = getattr(request.app.state, "mobility_client", None)
    if client is None:
        settings = request.app.state.settings
        client = MobilityHttpClient(
            base_url=settings.mobility_service_url or "http://mobility-api:8002",
            service_key=settings.internal_service_key,
            timeout_seconds=settings.internal_http_timeout_seconds,
        )
        request.app.state.mobility_client = client
    return client


def _rider_from_json(raw: dict[str, object]) -> RiderSummaryDTO:
    return RiderSummaryDTO(
        id=UUID(str(raw["id"])),
        user_id=UUID(str(raw["user_id"])),
        full_name=str(raw.get("full_name", "")),
        vehicle_type=str(raw.get("vehicle_type", "motorcycle")),
        capacity_units=int(raw.get("capacity_units", 4)),
        verification_status=RiderVerificationStatus(
            str(raw.get("verification_status", "pending_docs"))
        ),
    )


def _assignment_from_json(raw: dict[str, object]) -> DeliveryAssignmentDTO:
    completed = raw.get("completed_at")
    return DeliveryAssignmentDTO(
        id=UUID(str(raw["id"])),
        order_id=UUID(str(raw["order_id"])),
        rider_id=UUID(str(raw["rider_id"])),
        assigned_at=_utc(str(raw["assigned_at"])),
        status=AssignmentStatus(str(raw.get("status", "active"))),
        completed_at=_utc(str(completed)) if completed else None,
    )


def zone_from_json(raw: dict[str, object]) -> ServiceZoneDTO:
    poly_raw = raw.get("polygon", [])
    polygon = [
        (float(pair[0]), float(pair[1]))
        for pair in (poly_raw if isinstance(poly_raw, list) else [])
    ]
    return ServiceZoneDTO(
        id=UUID(str(raw["id"])),
        name=str(raw["name"]),
        base_fee=Money(centavos=int(raw["base_fee_centavos"])),
        polygon=polygon,
        is_active=bool(raw.get("is_active", True)),
    )


class HttpRiderRepository:
    """Implements RiderRepository over HTTP against mobility-api."""

    def __init__(self, client: MobilityHttpClient) -> None:
        self._client = client

    async def get_by_id(self, rider_id: UUID) -> RiderSummaryDTO | None:
        raw = await self._client.get_rider(rider_id)
        return _rider_from_json(raw) if raw else None

    async def get_by_user(self, user_id: UUID) -> RiderSummaryDTO | None:
        raw = await self._client.get_rider_by_user(user_id)
        return _rider_from_json(raw) if raw else None

    async def list_all(self) -> list[RiderSummaryDTO]:
        return [_rider_from_json(r) for r in await self._client.list_riders()]

    async def save(self, rider: RiderSummaryDTO) -> None:
        if rider.verification_status == RiderVerificationStatus.VERIFIED:
            await self._client.verify_rider(rider.id)
        elif rider.verification_status == RiderVerificationStatus.SUSPENDED:
            await self._client.suspend_rider(rider.id)


class HttpDeliveryAssignmentRepository:
    """Implements DeliveryAssignmentRepository over HTTP against mobility-api."""

    def __init__(self, client: MobilityHttpClient) -> None:
        self._client = client

    async def get_active_for_order(self, order_id: UUID) -> DeliveryAssignmentDTO | None:
        raw = await self._client.get_active_assignment_for_order(order_id)
        return _assignment_from_json(raw) if raw else None

    async def list_active_for_rider(self, rider_id: UUID) -> list[DeliveryAssignmentDTO]:
        rows = await self._client.list_assignments(active_only=True)
        return [_assignment_from_json(r) for r in rows if str(r["rider_id"]) == str(rider_id)]

    async def count_today_for_rider(self, rider_id: UUID) -> int:
        today = datetime.now(UTC).date()
        rows = await self._client.list_assignments(active_only=False)
        return sum(
            1
            for r in rows
            if str(r["rider_id"]) == str(rider_id) and _utc(str(r["assigned_at"])).date() == today
        )

    async def save(self, assignment: DeliveryAssignmentDTO) -> None:
        await self._client.save_assignment_status(
            assignment.id,
            status=assignment.status.value,
            completed_at=assignment.completed_at.isoformat() if assignment.completed_at else None,
        )


class HttpDispatchAdapter:
    """Implements AdminService dispatch operations over HTTP against mobility-api."""

    def __init__(self, client: MobilityHttpClient) -> None:
        self._client = client

    async def verify_rider(self, rider_id: UUID) -> RiderSummaryDTO:
        raw = await self._client.verify_rider(rider_id)
        return _rider_from_json(raw)

    async def suspend_rider(self, rider_id: UUID) -> RiderSummaryDTO:
        raw = await self._client.suspend_rider(rider_id)
        return _rider_from_json(raw)

    async def reassign_order(
        self, *, order_id: UUID, new_rider_id: UUID
    ) -> DeliveryAssignmentDTO:
        raw = await self._client.reassign_order(order_id, new_rider_id=new_rider_id)
        return _assignment_from_json(raw)

    async def create_zone(
        self,
        *,
        name: str,
        base_fee_centavos: int,
        polygon: list[tuple[float, float]],
    ) -> ServiceZoneDTO:
        raw = await self._client.create_zone(
            name=name,
            base_fee_centavos=base_fee_centavos,
            polygon=[[lat, lng] for lat, lng in polygon],
        )
        return zone_from_json(raw)

    async def update_zone(
        self,
        zone_id: UUID,
        *,
        name: str,
        base_fee_centavos: int,
        polygon: list[tuple[float, float]],
    ) -> ServiceZoneDTO:
        raw = await self._client.update_zone(
            zone_id,
            name=name,
            base_fee_centavos=base_fee_centavos,
            polygon=[[lat, lng] for lat, lng in polygon],
        )
        return zone_from_json(raw)

    async def list_zones(self) -> list[ServiceZoneDTO]:
        return [zone_from_json(z) for z in await self._client.list_zones()]

    async def list_online_verified_riders(self) -> list[dict[str, object]]:
        return await self._client.list_online_verified_riders()
