"""Unit tests for M3 combining original A*/good-match, TravelTimeProvider, and VRPTW."""

from datetime import UTC, datetime, timedelta

import pytest

from mobility_api.modules.intelligence.domain.m3_optimizer import (
    AStarTravelTimeAdapter,
    CandidateRider,
    DeliveryOptimizer,
    DeliveryQuoteRequest,
    RoadFactorTravelTimeAdapter,
    RouteStop,
    assign_orders,
    astar_path,
    build_route_plan,
    find_unassigned_orders,
    haversine_km,
    is_good_match,
    optimize_delivery,
    path_distance_km,
)
from zippo_shared.domain.value_objects import GeoPoint, uuid7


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
    assert quote.recommended_rider.route_steps
    actions = [step.action for step in quote.recommended_rider.route_steps]
    assert "pickup" in actions
    assert actions[-1] == "dropoff"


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


@pytest.mark.asyncio
async def test_m3_prefers_good_match_rider_and_astar_adapter() -> None:
    now = datetime(2026, 11, 28, 4, 0, tzinfo=UTC)
    vendor_pt = GeoPoint(14.8350, 120.2830)
    dropoff_pt = GeoPoint(14.8390, 120.2860)

    r_low_rating = CandidateRider(
        rider_id=uuid7(),
        current_point=vendor_pt,
        active_load_units=0,
        capacity_units=3,
        recent_jobs_today=0,
        average_rating=3.9,
    )
    r_good = CandidateRider(
        rider_id=uuid7(),
        current_point=GeoPoint(14.8360, 120.2840),
        active_load_units=0,
        capacity_units=3,
        recent_jobs_today=2,
        average_rating=4.9,
    )

    optimizer = DeliveryOptimizer(
        AStarTravelTimeAdapter(traffic_multiplier=1.10),
        traffic_multiplier=1.10,
    )
    quote = await optimizer.evaluate_window(
        request=DeliveryQuoteRequest(
            vendor_point=vendor_pt,
            dropoff_point=dropoff_pt,
            prep_minutes=0,
            window_start=now,
            window_end=now + timedelta(minutes=45),
            now=now,
        ),
        riders=[r_low_rating, r_good],
    )
    assert quote.feasible is True
    assert quote.recommended_rider is not None
    assert quote.recommended_rider.rider_id == r_good.rider_id
    assert quote.recommended_rider.is_good_match is True


@pytest.mark.asyncio
async def test_m3_vrptw_inserts_into_active_stops_and_protects_existing_windows() -> None:
    now = datetime(2026, 11, 28, 5, 0, tzinfo=UTC)
    p1 = GeoPoint(14.8350, 120.2830)
    d1 = GeoPoint(14.8480, 120.2950)
    p2 = GeoPoint(14.8355, 120.2835)
    d2 = GeoPoint(14.8250, 120.2720)  # opposite direction from d1

    # Tight rider must finish d1 by +12m and cannot also make new-order by +14m
    tight_rider = CandidateRider(
        rider_id=uuid7(),
        current_point=GeoPoint(14.8340, 120.2820),
        active_load_units=0,
        capacity_units=2,
        recent_jobs_today=1,
        active_stops=(
            RouteStop(
                order_id="existing-tight",
                action="pickup",
                point=p1,
                earliest=now,
                latest=now + timedelta(minutes=12),
                service_seconds=60,
                load_delta=1,
            ),
            RouteStop(
                order_id="existing-tight",
                action="dropoff",
                point=d1,
                earliest=now,
                latest=now + timedelta(minutes=12),
                service_seconds=240,
                load_delta=-1,
            ),
        ),
    )
    slack_rider = CandidateRider(
        rider_id=uuid7(),
        current_point=GeoPoint(14.8340, 120.2820),
        active_load_units=0,
        capacity_units=2,
        recent_jobs_today=2,
        active_stops=(
            RouteStop(
                order_id="existing-slack",
                action="pickup",
                point=p1,
                earliest=now,
                latest=now + timedelta(minutes=40),
                service_seconds=60,
                load_delta=1,
            ),
            RouteStop(
                order_id="existing-slack",
                action="dropoff",
                point=d1,
                earliest=now,
                latest=now + timedelta(minutes=45),
                service_seconds=240,
                load_delta=-1,
            ),
        ),
    )

    optimizer = DeliveryOptimizer(AStarTravelTimeAdapter())
    quote = await optimizer.evaluate_window(
        request=DeliveryQuoteRequest(
            order_id="new-order",
            vendor_point=p2,
            dropoff_point=d2,
            prep_minutes=0,
            window_start=now,
            window_end=now + timedelta(minutes=14),
            now=now,
            parcel_units=1,
        ),
        riders=[tight_rider, slack_rider],
    )
    assert quote.feasible is True
    assert quote.recommended_rider is not None
    assert quote.recommended_rider.rider_id == slack_rider.rider_id
    # Precedence preserved for both orders on slack_rider
    stops = quote.recommended_rider.planned_stops
    p_idx = next(
        i for i, s in enumerate(stops) if s.order_id == "new-order" and s.action == "pickup"
    )
    d_idx = next(
        i for i, s in enumerate(stops) if s.order_id == "new-order" and s.action == "dropoff"
    )
    assert p_idx < d_idx


@pytest.mark.asyncio
async def test_m3_vrptw_enforces_cumulative_parcel_capacity_along_route() -> None:
    now = datetime(2026, 11, 28, 5, 0, tzinfo=UTC)
    p1 = GeoPoint(14.8350, 120.2830)
    d1 = GeoPoint(14.8400, 120.2870)
    p2 = GeoPoint(14.8355, 120.2835)
    d2 = GeoPoint(14.8410, 120.2880)

    # Capacity is 2, existing order already uses 2 units -> new 1-unit order CANNOT interleave,
    # it must be scheduled sequentially AFTER existing order's dropoff!
    rider = CandidateRider(
        rider_id=uuid7(),
        current_point=p1,
        active_load_units=0,
        capacity_units=2,
        recent_jobs_today=0,
        active_stops=(
            RouteStop(
                order_id="o1",
                action="pickup",
                point=p1,
                earliest=now,
                latest=now + timedelta(minutes=30),
                service_seconds=60,
                load_delta=2,
            ),
            RouteStop(
                order_id="o1",
                action="dropoff",
                point=d1,
                earliest=now,
                latest=now + timedelta(minutes=30),
                service_seconds=240,
                load_delta=-2,
            ),
        ),
    )

    optimizer = DeliveryOptimizer(AStarTravelTimeAdapter())
    quote = await optimizer.evaluate_window(
        request=DeliveryQuoteRequest(
            order_id="o2",
            vendor_point=p2,
            dropoff_point=d2,
            prep_minutes=0,
            window_start=now,
            window_end=now + timedelta(minutes=60),
            now=now,
            parcel_units=1,
        ),
        riders=[rider],
    )
    assert quote.feasible is True
    assert quote.recommended_rider is not None
    stop_keys = [(s.order_id, s.action) for s in quote.recommended_rider.planned_stops]
    assert stop_keys == [("o1", "pickup"), ("o1", "dropoff"), ("o2", "pickup"), ("o2", "dropoff")]


@pytest.mark.asyncio
async def test_m3_optimize_batch_combines_vrptw_and_astar() -> None:
    now = datetime(2026, 11, 28, 6, 0, tzinfo=UTC)
    riders = [
        CandidateRider(
            rider_id=uuid7(),
            current_point=GeoPoint(14.835, 120.283),
            active_load_units=0,
            capacity_units=2,
            recent_jobs_today=0,
            average_rating=4.8,
            name="Rider A",
        ),
        CandidateRider(
            rider_id=uuid7(),
            current_point=GeoPoint(14.850, 120.260),
            active_load_units=0,
            capacity_units=2,
            recent_jobs_today=0,
            average_rating=4.7,
            name="Rider B",
        ),
    ]
    requests = [
        DeliveryQuoteRequest(
            order_id="ord-1",
            vendor_point=GeoPoint(14.836, 120.284),
            dropoff_point=GeoPoint(14.839, 120.287),
            prep_minutes=5,
            window_start=now,
            window_end=now + timedelta(minutes=45),
            now=now,
            priority=2,
        ),
        DeliveryQuoteRequest(
            order_id="ord-2",
            vendor_point=GeoPoint(14.851, 120.261),
            dropoff_point=GeoPoint(14.854, 120.264),
            prep_minutes=5,
            window_start=now,
            window_end=now + timedelta(minutes=45),
            now=now,
            priority=1,
        ),
        DeliveryQuoteRequest(
            order_id="ord-impossible",
            vendor_point=GeoPoint(14.836, 120.284),
            dropoff_point=GeoPoint(14.880, 120.220),
            prep_minutes=30,
            window_start=now,
            window_end=now + timedelta(minutes=15),
            now=now,
        ),
    ]

    optimizer = DeliveryOptimizer(AStarTravelTimeAdapter())
    result = await optimizer.optimize_batch(requests=requests, riders=riders, now=now)
    assert result.unassigned_order_ids == ("ord-impossible",)
    assigned_ids = {oid for route in result.routes for oid in route.order_ids}
    assert assigned_ids == {"ord-1", "ord-2"}
    assert all(len(route.route_steps) >= 2 for route in result.routes)


def test_original_astar_and_dict_vrptw_api_compatibility() -> None:
    start = (14.8350, 120.2830)
    goal = (14.8420, 120.2890)
    path = astar_path(start, goal)
    assert path[0] == start
    assert path[-1] == goal
    assert path_distance_km(path) >= haversine_km(start, goal) - 1e-9

    rider_good = {
        "id": "r1",
        "name": "Kuya Bong",
        "current_lat": 14.8355,
        "current_lng": 120.2835,
        "capacity": 2,
        "speed_kmph": 24.0,
        "average_rating": 4.9,
        "available": True,
    }
    rider_off = {
        "id": "r2",
        "name": "Offline",
        "current_lat": 14.8355,
        "current_lng": 120.2835,
        "capacity": 2,
        "available": False,
    }
    orders = [
        {
            "id": "o1",
            "vendor_id": "v1",
            "pickup_lat": 14.8360,
            "pickup_lng": 120.2840,
            "dropoff_lat": 14.8390,
            "dropoff_lng": 120.2865,
            "promised_minutes": 30,
            "priority": 2,
        },
        {
            "id": "o2",
            "vendor_id": "v2",
            "pickup_lat": 14.8362,
            "pickup_lng": 120.2842,
            "dropoff_lat": 14.8470,
            "dropoff_lng": 120.2940,
            "promised_minutes": 45,
            "priority": 1,
        },
        {
            "id": "o3-late",
            "vendor_id": "v3",
            "pickup_lat": 14.8362,
            "pickup_lng": 120.2842,
            "dropoff_lat": 14.8750,
            "dropoff_lng": 120.2300,
            "prep_minutes": 25,
            "promised_minutes": 10,
            "priority": 3,
        },
    ]

    assert is_good_match(rider_good, orders[0], traffic_multiplier=1.10) is True
    assert is_good_match(rider_good, orders[0], traffic_multiplier=1.35) is False

    assignments = assign_orders(orders, [rider_good, rider_off], traffic_multiplier=1.10)
    assert len(assignments) == 1
    assert set(assignments[0]["order_ids"]) == {"o1", "o2"}
    assert assignments[0]["method"] == "vrptw_astar_delivery_optimizer"
    assert find_unassigned_orders(orders, assignments)[0]["id"] == "o3-late"

    result = optimize_delivery(orders, [rider_good, rider_off], traffic_multiplier=1.10)
    assert result["summary"]["assigned_count"] == 2
    assert result["summary"]["unassigned_count"] == 1
    assert result["summary"]["rider_count_used"] == 1

    direct_plan = build_route_plan(rider_good, orders[:2], traffic_multiplier=1.10)
    assert direct_plan["feasible"] is True
    assert any(step["action"] == "route" for step in direct_plan["route_steps"])
    assert any(step["action"] == "pickup" for step in direct_plan["route_steps"])
    assert any(step["action"] == "dropoff" for step in direct_plan["route_steps"])
