"""Hard-constraint filtering and soft-criterion relaxation for M1 (PRD 7.4).

Hard constraints (never relaxed):
- price <= budget_max
- product is_active and stock_qty > 0
- vendor approved, open, and able to fulfill by requested window
- product lead_time + estimated delivery_minutes <= available time before window_end
- delivery point inside serviceable zone
"""

from __future__ import annotations

from datetime import datetime, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

from mobility_api.modules.intelligence.domain.m1.models import GiftFilterQuery
from zippo_shared.domain.contracts import CatalogProductDTO as Product
from zippo_shared.domain.contracts import CatalogVendorDTO as Vendor


def to_manila_window_start(window_start: datetime) -> datetime:
    """Convert timezone-aware window_start to Asia/Manila local time."""
    if window_start.tzinfo is not None:
        return window_start.astimezone(ZoneInfo("Asia/Manila"))
    return window_start


def filter_hard_constraints(
    *,
    query: GiftFilterQuery,
    products: list[Product],
    vendors_by_id: dict[UUID, Vendor],
) -> list[tuple[Product, Vendor]]:
    """Apply non-negotiable budget, inventory, vendor, and lead-time constraints."""
    local_window_start = to_manila_window_start(query.window_start)
    hard_survivors: list[tuple[Product, Vendor]] = []
    for product in products:
        if not product.is_active or product.stock_qty <= 0:
            continue
        if product.price > query.budget_max:
            continue
        vendor = vendors_by_id.get(product.vendor_id)
        if vendor is None or not vendor.is_open_for_window(local_window_start):
            continue
        ready_and_delivered_at = query.now + timedelta(
            minutes=product.lead_time_minutes + query.estimated_delivery_minutes
        )
        if ready_and_delivered_at > query.window_end:
            continue
        hard_survivors.append((product, vendor))
    return hard_survivors


def matches_occasion(product: Product, occ_norm: str) -> bool:
    """Return True if product matches normalized occasion tag (or open query)."""
    if occ_norm in {"", "other"}:
        return True
    return any(t.strip().lower() == occ_norm for t in product.occasion_tags)


def matches_recipient(product: Product, rec_norm: str) -> bool:
    """Return True if product matches normalized recipient tag (or open query)."""
    if not rec_norm:
        return True
    return any(t.strip().lower() == rec_norm for t in product.recipient_tags)


def apply_soft_relaxation(
    *,
    hard_survivors: list[tuple[Product, Vendor]],
    occ_norm: str,
    rec_norm: str,
    min_results: int = 3,
) -> tuple[list[tuple[Product, Vendor]], list[str]]:
    """Relax soft criteria in PRD 7.4 order: occasion first, then recipient."""
    relaxed: list[str] = []
    pool = [
        (p, v)
        for (p, v) in hard_survivors
        if matches_occasion(p, occ_norm) and matches_recipient(p, rec_norm)
    ]
    if len(pool) < min_results:
        pool_no_occ = [(p, v) for (p, v) in hard_survivors if matches_recipient(p, rec_norm)]
        if len(pool_no_occ) >= min_results or len(pool_no_occ) > len(pool):
            pool = pool_no_occ
            relaxed.append("occasion")
        if len(pool) < min_results and len(hard_survivors) > len(pool):
            pool = list(hard_survivors)
            if "occasion" not in relaxed:
                relaxed.append("occasion")
            relaxed.append("recipient")
    return pool, relaxed
