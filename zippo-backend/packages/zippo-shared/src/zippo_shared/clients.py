"""Typed async HTTP clients for internal service-to-service communication."""

from __future__ import annotations

from typing import Any
from uuid import UUID

import httpx

from zippo_shared.internal_auth import INTERNAL_KEY_HEADER


class InternalServiceError(RuntimeError):
    """Raised when an internal HTTP call between services fails."""

    def __init__(self, service: str, status_code: int | None, detail: str) -> None:
        super().__init__(f"Internal call to {service} failed (status={status_code}): {detail}")
        self.service = service
        self.status_code = status_code
        self.detail = detail


class InternalHttpClient:
    """Lightweight async httpx client injecting service-key and request-ID headers."""

    def __init__(
        self,
        *,
        base_url: str,
        service_key: str,
        service_label: str,
        timeout_seconds: float = 10.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._service_key = service_key
        self._service_label = service_label
        self._timeout = timeout_seconds
        self._transport = transport

    async def request_json(
        self,
        method: str,
        path: str,
        *,
        json_body: dict[str, Any] | list[Any] | None = None,
        params: dict[str, Any] | None = None,
        request_id: str | None = None,
    ) -> dict[str, Any]:
        headers = {INTERNAL_KEY_HEADER: self._service_key}
        if request_id:
            headers["X-Request-ID"] = request_id
        try:
            async with httpx.AsyncClient(
                base_url=self._base_url,
                timeout=self._timeout,
                transport=self._transport,
            ) as client:
                response = await client.request(
                    method,
                    path,
                    json=json_body,
                    params=params,
                    headers=headers,
                )
        except httpx.HTTPError as exc:
            raise InternalServiceError(self._service_label, None, str(exc)) from exc

        if response.status_code >= 400:
            raise InternalServiceError(
                self._service_label,
                response.status_code,
                response.text[:500],
            )
        data = response.json()
        return data if isinstance(data, dict) else {"data": data}


class MobilityHttpClient(InternalHttpClient):
    """Internal HTTP client used by core-api and worker to call mobility-api."""

    def __init__(
        self,
        *,
        base_url: str,
        service_key: str,
        timeout_seconds: float = 10.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        super().__init__(
            base_url=base_url,
            service_key=service_key,
            service_label="mobility-api",
            timeout_seconds=timeout_seconds,
            transport=transport,
        )

    async def auto_dispatch_order(
        self,
        order_id: UUID,
        *,
        snapshot: dict[str, Any] | None = None,
        request_id: str | None = None,
    ) -> dict[str, Any]:
        return await self.request_json(
            "POST",
            f"/internal/v1/dispatch/orders/{order_id}/auto-dispatch",
            json_body=snapshot,
            request_id=request_id,
        )

    async def reassign_order(
        self,
        order_id: UUID,
        *,
        new_rider_id: UUID,
    ) -> dict[str, Any]:
        return await self.request_json(
            "POST",
            f"/internal/v1/dispatch/orders/{order_id}/reassign",
            json_body={"new_rider_id": str(new_rider_id)},
        )

    async def run_dispatch_sweep(self, *, request_id: str | None = None) -> dict[str, Any]:
        return await self.request_json(
            "POST",
            "/internal/v1/dispatch/sweep",
            request_id=request_id,
        )

    async def list_zones(self) -> list[dict[str, Any]]:
        data = await self.request_json("GET", "/internal/v1/zones")
        return list(data.get("zones", []))

    async def create_zone(
        self,
        *,
        name: str,
        base_fee_centavos: int,
        polygon: list[list[float]],
    ) -> dict[str, Any]:
        return await self.request_json(
            "POST",
            "/internal/v1/zones",
            json_body={
                "name": name,
                "base_fee_centavos": base_fee_centavos,
                "polygon": polygon,
            },
        )

    async def update_zone(
        self,
        zone_id: UUID,
        *,
        name: str,
        base_fee_centavos: int,
        polygon: list[list[float]],
    ) -> dict[str, Any]:
        return await self.request_json(
            "PUT",
            f"/internal/v1/zones/{zone_id}",
            json_body={
                "name": name,
                "base_fee_centavos": base_fee_centavos,
                "polygon": polygon,
            },
        )

    async def check_service_zone(self, *, lat: float, lng: float) -> dict[str, Any]:
        return await self.request_json(
            "GET",
            "/internal/v1/zones/check",
            params={"lat": lat, "lng": lng},
        )

    async def list_riders(self) -> list[dict[str, Any]]:
        data = await self.request_json("GET", "/internal/v1/riders")
        return list(data.get("riders", []))

    async def list_online_verified_riders(self) -> list[dict[str, Any]]:
        data = await self.request_json("GET", "/internal/v1/riders/online")
        return list(data.get("riders", []))

    async def get_rider(self, rider_id: UUID) -> dict[str, Any] | None:
        try:
            return await self.request_json("GET", f"/internal/v1/riders/{rider_id}")
        except InternalServiceError as exc:
            if exc.status_code == 404:
                return None
            raise

    async def get_rider_by_user(self, user_id: UUID) -> dict[str, Any] | None:
        try:
            return await self.request_json("GET", f"/internal/v1/riders/by-user/{user_id}")
        except InternalServiceError as exc:
            if exc.status_code == 404:
                return None
            raise

    async def batch_riders(self, rider_ids: list[UUID]) -> list[dict[str, Any]]:
        if not rider_ids:
            return []
        data = await self.request_json(
            "POST",
            "/internal/v1/riders/batch",
            json_body={"ids": [str(rid) for rid in rider_ids]},
        )
        return list(data.get("riders", []))

    async def verify_rider(self, rider_id: UUID) -> dict[str, Any]:
        return await self.request_json("POST", f"/internal/v1/riders/{rider_id}/verify")

    async def suspend_rider(self, rider_id: UUID) -> dict[str, Any]:
        return await self.request_json("POST", f"/internal/v1/riders/{rider_id}/suspend")

    async def list_rider_docs(self) -> list[dict[str, Any]]:
        data = await self.request_json("GET", "/internal/v1/rider-docs")
        return list(data.get("documents", []))

    async def list_shifts(self, *, active_only: bool = False) -> list[dict[str, Any]]:
        path = "/internal/v1/shifts/active" if active_only else "/internal/v1/shifts"
        data = await self.request_json("GET", path)
        return list(data.get("shifts", []))

    async def get_latest_rider_location(self, rider_id: UUID) -> dict[str, Any] | None:
        data = await self.request_json("GET", f"/internal/v1/riders/{rider_id}/latest-location")
        return data.get("location")

    async def list_assignments(self, *, active_only: bool = False) -> list[dict[str, Any]]:
        path = "/internal/v1/assignments/active" if active_only else "/internal/v1/assignments"
        data = await self.request_json("GET", path)
        return list(data.get("assignments", []))

    async def get_active_assignment_for_order(self, order_id: UUID) -> dict[str, Any] | None:
        try:
            return await self.request_json(
                "GET", f"/internal/v1/assignments/by-order/{order_id}"
            )
        except InternalServiceError as exc:
            if exc.status_code == 404:
                return None
            raise

    async def list_active_assignments_for_orders(
        self, order_ids: list[UUID]
    ) -> list[dict[str, Any]]:
        if not order_ids:
            return []
        data = await self.request_json(
            "POST",
            "/internal/v1/assignments/active-by-orders",
            json_body={"order_ids": [str(oid) for oid in order_ids]},
        )
        return list(data.get("assignments", []))

    async def save_assignment_status(
        self,
        assignment_id: UUID,
        *,
        status: str,
        completed_at: str | None = None,
    ) -> dict[str, Any]:
        return await self.request_json(
            "PATCH",
            f"/internal/v1/assignments/{assignment_id}",
            json_body={"status": status, "completed_at": completed_at},
        )

    async def get_gift_request(self, gift_request_id: UUID) -> dict[str, Any] | None:
        try:
            return await self.request_json(
                "GET", f"/internal/v1/intelligence/gift-requests/{gift_request_id}"
            )
        except InternalServiceError as exc:
            if exc.status_code == 404:
                return None
            raise

    async def get_intelligence_metrics_snapshot(self) -> dict[str, Any]:
        return await self.request_json("GET", "/internal/v1/intelligence/metrics-snapshot")

    async def list_recent_recommendation_runs(self, *, limit: int = 25) -> list[dict[str, Any]]:
        data = await self.request_json(
            "GET",
            "/internal/v1/intelligence/recent-runs",
            params={"limit": limit},
        )
        return list(data.get("runs", []))

    async def list_vendor_recommendation_items(self, vendor_id: UUID) -> list[dict[str, Any]]:
        data = await self.request_json(
            "GET", f"/internal/v1/intelligence/vendors/{vendor_id}/recommendations"
        )
        return list(data.get("items", []))


class CoreHttpClient(InternalHttpClient):
    """Internal HTTP client used by mobility-api and worker to call core-api."""

    def __init__(
        self,
        *,
        base_url: str,
        service_key: str,
        timeout_seconds: float = 10.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        super().__init__(
            base_url=base_url,
            service_key=service_key,
            service_label="core-api",
            timeout_seconds=timeout_seconds,
            transport=transport,
        )

    async def get_active_config(self) -> dict[str, Any]:
        return await self.request_json("GET", "/internal/v1/config/active")

    async def list_feature_flags(self) -> list[dict[str, Any]]:
        data = await self.request_json("GET", "/internal/v1/feature-flags")
        return list(data.get("flags", []))

    async def list_active_products(self) -> list[dict[str, Any]]:
        data = await self.request_json("GET", "/internal/v1/catalog/products")
        return list(data.get("products", []))

    async def list_approved_vendors(self) -> list[dict[str, Any]]:
        data = await self.request_json("GET", "/internal/v1/catalog/vendors")
        return list(data.get("vendors", []))

    async def increment_product_impressions(self, product_ids: list[UUID]) -> None:
        if not product_ids:
            return
        await self.request_json(
            "POST",
            "/internal/v1/catalog/products/impressions",
            json_body={"ids": [str(pid) for pid in product_ids]},
        )

    async def batch_products(self, product_ids: list[UUID]) -> list[dict[str, Any]]:
        if not product_ids:
            return []
        data = await self.request_json(
            "POST",
            "/internal/v1/catalog/products/batch",
            json_body={"ids": [str(pid) for pid in product_ids]},
        )
        return list(data.get("products", []))

    async def batch_vendors(self, vendor_ids: list[UUID]) -> list[dict[str, Any]]:
        if not vendor_ids:
            return []
        data = await self.request_json(
            "POST",
            "/internal/v1/catalog/vendors/batch",
            json_body={"ids": [str(vid) for vid in vendor_ids]},
        )
        return list(data.get("vendors", []))

    async def get_user(self, user_id: UUID) -> dict[str, Any] | None:
        try:
            return await self.request_json("GET", f"/internal/v1/users/{user_id}")
        except InternalServiceError as exc:
            if exc.status_code == 404:
                return None
            raise

    async def batch_users(self, user_ids: list[UUID]) -> list[dict[str, Any]]:
        if not user_ids:
            return []
        data = await self.request_json(
            "POST",
            "/internal/v1/users/batch",
            json_body={"ids": [str(uid) for uid in user_ids]},
        )
        return list(data.get("users", []))

    async def get_ops_recipient(self) -> UUID | None:
        data = await self.request_json("GET", "/internal/v1/users/ops-recipient")
        uid = data.get("user_id")
        return UUID(str(uid)) if uid else None

    async def get_rider_cash_balance(self, rider_id: UUID) -> dict[str, Any]:
        return await self.request_json("GET", f"/internal/v1/cash/rider-balances/{rider_id}")

    async def get_over_cap_riders(self) -> list[str]:
        data = await self.request_json("GET", "/internal/v1/cash/over-cap-riders")
        return [str(rid) for rid in data.get("rider_ids", [])]

    async def get_collected_order_ids(self, order_ids: list[UUID]) -> set[UUID]:
        if not order_ids:
            return set()
        data = await self.request_json(
            "POST",
            "/internal/v1/cash/collected-order-ids",
            json_body={"order_ids": [str(oid) for oid in order_ids]},
        )
        return {UUID(str(oid)) for oid in data.get("order_ids", [])}

    async def get_waived_order_ids(self, order_ids: list[UUID]) -> set[UUID]:
        if not order_ids:
            return set()
        data = await self.request_json(
            "POST",
            "/internal/v1/cash/waived-order-ids",
            json_body={"order_ids": [str(oid) for oid in order_ids]},
        )
        return {UUID(str(oid)) for oid in data.get("order_ids", [])}

    async def get_order_summary(self, order_id: UUID) -> dict[str, Any] | None:
        try:
            return await self.request_json("GET", f"/internal/v1/orders/{order_id}/summary")
        except InternalServiceError as exc:
            if exc.status_code == 404:
                return None
            raise

    async def batch_orders(self, order_ids: list[UUID]) -> list[dict[str, Any]]:
        if not order_ids:
            return []
        data = await self.request_json(
            "POST",
            "/internal/v1/orders/batch",
            json_body={"ids": [str(oid) for oid in order_ids]},
        )
        return list(data.get("orders", []))

    async def list_orders_awaiting_rider(self) -> list[dict[str, Any]]:
        data = await self.request_json("GET", "/internal/v1/orders/awaiting-rider")
        return list(data.get("orders", []))

    async def transition_order_from_dispatch(
        self,
        order_id: UUID,
        *,
        target_status: str,
        actor_id: UUID | None,
        reason: str,
    ) -> dict[str, Any]:
        return await self.request_json(
            "POST",
            f"/internal/v1/orders/{order_id}/dispatch-transition",
            json_body={
                "target_status": target_status,
                "actor_id": str(actor_id) if actor_id else None,
                "reason": reason,
            },
        )

    async def expire_pending_vendor_orders(self) -> dict[str, Any]:
        return await self.request_json("POST", "/internal/v1/orders/expire-vendor-pending")

    async def enqueue_notification(
        self,
        *,
        user_id: UUID,
        channel: str,
        template: str,
        payload: dict[str, Any],
        dedupe_key: str | None = None,
    ) -> dict[str, Any]:
        return await self.request_json(
            "POST",
            "/internal/v1/notifications/enqueue",
            json_body={
                "user_id": str(user_id),
                "channel": channel,
                "template": template,
                "payload": payload,
                "dedupe_key": dedupe_key,
            },
        )
