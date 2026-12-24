"""Dict-based compatibility and batch API preserving the original optimizer surface."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from datetime import UTC, datetime, timedelta
from typing import Any

from zippo_shared.domain.value_objects import GeoPoint

from mobility_api.modules.intelligence.domain.m3.models import (
    CandidateRider,
    RouteSchedule,
    RouteStop,
)
from mobility_api.modules.intelligence.domain.m3.routing.astar import astar_path, path_distance_km
from mobility_api.modules.intelligence.domain.m3.routing.constants import (
    DEFAULT_SPEED_KMPH,
    DEFAULT_TRAFFIC_MULTIPLIER,
)
from mobility_api.modules.intelligence.domain.m3.routing.geo import (
    Assignment,
    LegFn,
    Order,
    Point,
    Rider,
    haversine_km,
    safe_float,
    safe_int,
)
from mobility_api.modules.intelligence.domain.m3.scoring.heuristics import (
    estimate_minutes,
    rider_point,
    rider_rating,
    urgency_penalty_values,
)
from mobility_api.modules.intelligence.domain.m3.vrptw.batch_solver import solve_vrptw_batch
from mobility_api.modules.intelligence.domain.m3.vrptw.simulation import (
    route_order_ids,
    simulate_route,
)
from mobility_api.modules.intelligence.domain.m3.vrptw.step_expansion import build_astar_route_steps
from mobility_api.modules.intelligence.domain.m3.vrptw.stop_builders import (
    batch_item_from_order_dict,
)


def candidate_from_rider_dict(rider: Rider) -> CandidateRider:
    point = rider_point(rider)
    return CandidateRider(
        rider_id=rider.get("id"),
        current_point=GeoPoint(point[0], point[1]),
        active_load_units=max(safe_int(rider.get("active_load_units"), 0), 0),
        capacity_units=max(safe_int(rider.get("capacity"), 3), 1),
        recent_jobs_today=max(safe_int(rider.get("recent_jobs_today"), 0), 0),
        speed_kmph=safe_float(rider.get("speed_kmph"), DEFAULT_SPEED_KMPH),
        average_rating=rider_rating(rider),
        available=rider.get("available", True) is not False,
        name=str(rider.get("name") or ""),
    )


def sync_astar_leg_fn(
    *,
    speed_kmph: float,
    traffic_multiplier: float,
    cache: dict[tuple[Point, Point], float],
) -> LegFn:
    speed = max(speed_kmph, 1.0)
    traffic = max(traffic_multiplier, 0.1)

    def _get_leg(origin: GeoPoint, dest: GeoPoint) -> tuple[int, float]:
        key = ((origin.lat, origin.lng), (dest.lat, dest.lng))
        dist_km = cache.get(key)
        if dist_km is None:
            dist_km = path_distance_km(astar_path(key[0], key[1]))
            cache[key] = dist_km
        travel_minutes = estimate_minutes(
            dist_km,
            speed_kmph=speed,
            traffic_multiplier=traffic,
            service_minutes=0.0,
        )
        return int(round(travel_minutes * 60.0)), dist_km

    return _get_leg


def assignment_dict_from_schedule(
    *,
    rider: Rider,
    candidate: CandidateRider,
    start_time: datetime,
    schedule: RouteSchedule,
    order_ids: Sequence[Any],
    feasible: bool = True,
) -> Assignment:
    steps = build_astar_route_steps(
        start_point=candidate.current_point,
        start_time=start_time,
        schedule=schedule,
    )
    return {
        "rider_id": rider.get("id"),
        "rider_name": rider.get("name"),
        "order_ids": list(order_ids),
        "route_steps": [step.to_dict() for step in steps],
        "total_distance_km": round(schedule.total_distance_km, 3),
        "estimated_total_minutes": round(schedule.total_duration_seconds / 60.0, 2),
        "total_wait_minutes": round(schedule.total_wait_seconds / 60.0, 2),
        "feasible": feasible,
        "method": "vrptw_astar_delivery_optimizer",
    }


def assign_orders(
    orders: Iterable[Order],
    riders: Iterable[Rider],
    traffic_multiplier: float = DEFAULT_TRAFFIC_MULTIPLIER,
    reference_time: datetime | None = None,
) -> list[Assignment]:
    """Assign orders to available riders via VRPTW insertion + local search + A*."""
    ref_time = reference_time or datetime.now(UTC)
    rider_dicts = [dict(r) for r in riders if r.get("available", True) is not False]
    if not rider_dicts:
        return []

    candidates = [candidate_from_rider_dict(r) for r in rider_dicts]
    rider_dict_by_id = {r.get("id"): r for r in rider_dicts}
    cand_by_id = {c.rider_id: c for c in candidates}

    items = [batch_item_from_order_dict(dict(o), ref_time) for o in orders]
    if not items:
        return []

    dist_cache: dict[tuple[Point, Point], float] = {}
    routes_map, schedules_map, _ = solve_vrptw_batch(
        items=items,
        riders=candidates,
        now=ref_time,
        get_leg_for_rider=lambda r: sync_astar_leg_fn(
            speed_kmph=r.speed_kmph,
            traffic_multiplier=traffic_multiplier,
            cache=dist_cache,
        ),
        traffic_multiplier=traffic_multiplier,
    )

    assignments: list[Assignment] = []
    for rid, stops in routes_map.items():
        if not stops or rid not in schedules_map:
            continue
        assignments.append(
            assignment_dict_from_schedule(
                rider=rider_dict_by_id[rid],
                candidate=cand_by_id[rid],
                start_time=ref_time,
                schedule=schedules_map[rid],
                order_ids=route_order_ids(stops),
                feasible=True,
            )
        )

    assignments.sort(key=lambda row: row["estimated_total_minutes"])
    return assignments


def build_route_plan(
    rider: Rider,
    orders: Sequence[Order],
    traffic_multiplier: float = DEFAULT_TRAFFIC_MULTIPLIER,
    reference_time: datetime | None = None,
) -> Assignment:
    """Build a VRPTW + A* route plan for a rider's assigned orders."""
    ref_time = reference_time or datetime.now(UTC)
    rider_copy = dict(rider)
    candidate = candidate_from_rider_dict(rider_copy)
    order_list = [dict(o) for o in orders]
    if not order_list:
        return {
            "rider_id": rider_copy.get("id"),
            "rider_name": rider_copy.get("name"),
            "order_ids": [],
            "route_steps": [],
            "total_distance_km": 0.0,
            "estimated_total_minutes": 0.0,
            "total_wait_minutes": 0.0,
            "feasible": True,
            "method": "vrptw_astar_delivery_optimizer",
        }

    dist_cache: dict[tuple[Point, Point], float] = {}
    leg_fn = sync_astar_leg_fn(
        speed_kmph=candidate.speed_kmph,
        traffic_multiplier=traffic_multiplier,
        cache=dist_cache,
    )
    items = [batch_item_from_order_dict(o, ref_time) for o in order_list]

    routes_map, schedules_map, unassigned = solve_vrptw_batch(
        items=items,
        riders=[candidate],
        now=ref_time,
        get_leg_for_rider=lambda _r: leg_fn,
        traffic_multiplier=traffic_multiplier,
        prefer_good_match=False,
    )
    stops = routes_map.get(candidate.rider_id, ())
    schedule = schedules_map.get(candidate.rider_id)
    if schedule is not None and not unassigned:
        return assignment_dict_from_schedule(
            rider=rider_copy,
            candidate=candidate,
            start_time=ref_time,
            schedule=schedule,
            order_ids=route_order_ids(stops),
            feasible=True,
        )

    # Fallback when called directly with an infeasible time-window / capacity set:
    # build nearest-neighbor pickup->dropoff legs with A* and flag feasible=False.
    remaining = list(items)
    ordered_stops: list[RouteStop] = []
    cur_point = candidate.current_point
    while remaining:
        best_idx = min(
            range(len(remaining)),
            key=lambda idx: max(
                haversine_km((cur_point.lat, cur_point.lng), remaining[idx].pickup)
                - urgency_penalty_values(
                    remaining[idx].priority, remaining[idx].promised_minutes
                )
                * 0.05,
                0.0,
            ),
        )
        chosen = remaining.pop(best_idx)
        ordered_stops.extend(chosen.stops)
        cur_point = GeoPoint(chosen.dropoff[0], chosen.dropoff[1])

    fallback_schedule = simulate_route(
        start_point=candidate.current_point,
        start_time=ref_time,
        initial_load=0,
        capacity_units=max(len(order_list) * 10, candidate.capacity_units),
        stops=[
            RouteStop(
                order_id=s.order_id,
                action=s.action,
                point=s.point,
                earliest=s.earliest,
                latest=ref_time + timedelta(days=365),
                service_seconds=s.service_seconds,
                load_delta=s.load_delta,
                priority=s.priority,
            )
            for s in ordered_stops
        ],
        get_leg=leg_fn,
    )
    assert fallback_schedule is not None
    return assignment_dict_from_schedule(
        rider=rider_copy,
        candidate=candidate,
        start_time=ref_time,
        schedule=fallback_schedule,
        order_ids=route_order_ids(ordered_stops),
        feasible=False,
    )


def find_unassigned_orders(
    orders: Iterable[Order],
    assignments: Sequence[Assignment],
) -> list[Order]:
    assigned_ids = {
        order_id for assignment in assignments for order_id in assignment.get("order_ids", [])
    }
    return [dict(order) for order in orders if order.get("id") not in assigned_ids]


def optimize_delivery(
    orders: Iterable[Order],
    riders: Iterable[Rider],
    traffic_multiplier: float = DEFAULT_TRAFFIC_MULTIPLIER,
    reference_time: datetime | None = None,
) -> dict[str, Any]:
    """One-shot VRPTW + A* optimizer output for API use."""
    order_list = [dict(order) for order in orders]
    assignments = assign_orders(
        order_list,
        riders,
        traffic_multiplier=traffic_multiplier,
        reference_time=reference_time,
    )
    unassigned = find_unassigned_orders(order_list, assignments)
    return {
        "assignments": assignments,
        "unassigned_orders": unassigned,
        "summary": {
            "assigned_count": sum(len(a.get("order_ids", [])) for a in assignments),
            "unassigned_count": len(unassigned),
            "rider_count_used": len(assignments),
            "method": "vrptw_astar_delivery_optimizer",
        },
    }
