"""Unit tests for M3 DeliveryOptimizer, TravelTimeProvider, and pre-pickup stop feasibility."""

from datetime import UTC, datetime, timedelta

import pytest

from zippo.modules.intelligence.domain.m3_optimizer import (
    CandidateRider,
    DeliveryOptimizer,
    DeliveryQuoteRequest,
    RoadFactorTravelTimeAdapter,
)
from zippo.shared.domain.value_objects import GeoPoint, uuid7


@pytest.mark.asyncio
async def test_m3_assigns_fastest_feasible_rider_and_breaks_ties_fairly() -> None:
    now = datetime(2026, 11, 28, 4, 0, tzinfo=UTC)
    vendor_pt = GeoPoint(14.8350, 120.2830)
    dropoff_pt = GeoPoint(14.8420, 120.2890)

    r_busy = CandidateRider(
        rider_id=uuid7(),
        current_point=vendor_pt,
        active_load_units=0,
        capacity_units=4,
        recent_jobs_today=5,
    )
    r_fair = CandidateRider(
        rider_id=uuid7(),
        current_point=vendor_pt,
        active_load_units=0,
        capacity_units=4,
        recent_jobs_today=1,
    )
    r_full = CandidateRider(
        rider_id=uuid7(),
        current_point=vendor_pt,
        active_load_units=4,
        capacity_units=4,
        recent_jobs_today=0,
    )

    optimizer = DeliveryOptimizer(RoadFactorTravelTimeAdapter())
    quote = await optimizer.evaluate_window(
        request=DeliveryQuoteRequest(
            vendor_point=vendor_pt,
            dropoff_point=dropoff_pt,
            prep_minutes=20,
            window_start=now + timedelta(minutes=30),
            window_end=now + timedelta(minutes=90),
            now=now,
        ),
        riders=[r_busy, r_fair, r_full],
    )
    assert quote.feasible is True
    assert quote.recommended_rider is not None
    assert quote.recommended_rider.rider_id == r_fair.rider_id
    assert all(r.rider_id != r_full.rider_id for r in quote.ranked_riders)


@pytest.mark.asyncio
async def test_m3_rejects_impossible_window_even_with_prepay_stop() -> None:
    now = datetime(2026, 11, 28, 4, 0, tzinfo=UTC)
    vendor_pt = GeoPoint(14.8350, 120.2830)
    dropoff_pt = GeoPoint(14.8650, 120.2400)  # Barretto far end
    buyer_pt = GeoPoint(14.8280, 120.2900)

    rider = CandidateRider(
        rider_id=uuid7(),
        current_point=GeoPoint(14.8200, 120.2950),
        active_load_units=0,
        capacity_units=4,
        recent_jobs_today=0,
    )
    optimizer = DeliveryOptimizer(RoadFactorTravelTimeAdapter())
    quote = await optimizer.evaluate_window(
        request=DeliveryQuoteRequest(
            vendor_point=vendor_pt,
            dropoff_point=dropoff_pt,
            prep_minutes=45,
            window_start=now + timedelta(minutes=10),
            window_end=now + timedelta(minutes=20),
            now=now,
            prepay_cash_point=buyer_pt,
        ),
        riders=[rider],
    )
    assert quote.feasible is False
    assert quote.recommended_rider is None
