"""M3: Delivery Optimizer & VRPTW Promise-Time Feasibility Engine (PRD 7.4).

Combines three layers into one unified domain module:
1. Original heuristic & A* geospatial routing (`delivery_optimizer.py`):
   - Haversine distance, bounded local-grid A* pathfinding (`astar_path`),
     traffic-aware `estimate_minutes`, `urgency_penalty`, and `is_good_match`
     rider-quality filtering.
2. Hexagonal production M3 (`TravelTimeProvider` port):
   - `RoadFactorTravelTimeAdapter` and `AStarTravelTimeAdapter` behind
     `TravelTimeProvider` for road-network / grid travel-time estimation.
   - Pre-pickup cash collection stop (`prepay_cash_point`), vendor prep time,
     capacity units, and fairness tie-break on `recent_jobs_today`.
3. VRPTW (Pickup-and-Delivery Vehicle Routing Problem with Time Windows):
   - Precedence-constrained multi-stop insertion (`cash_collect -> pickup -> dropoff`)
     supporting interleaved stops across active/pending orders.
   - Hard time-window `[earliest, latest]` enforcement with early-arrival wait
     simulation and cumulative parcel load capacity tracking along every leg.
   - Bounded intra-route and inter-route local search + unassigned rescue for
     multi-order batch optimization.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from zippo_shared.domain.value_objects import GeoPoint

from mobility_api.modules.intelligence.domain.m3.routing import (
    ASTAR_BASE_STEP_DEG,
    ASTAR_MAX_PATH_POINTS,
    ASTAR_PADDING_DEG,
    DEFAULT_PICKUP_SERVICE_MINUTES,
    DEFAULT_PREPAY_SERVICE_SECONDS,
    DEFAULT_SERVICE_MINUTES,
    DEFAULT_SPEED_KMPH,
    DEFAULT_TRAFFIC_MULTIPLIER,
    DEFAULT_WAIT_WEIGHT as _DEFAULT_WAIT_WEIGHT,
    EARTH_RADIUS_KM,
    GOOD_DISTANCE_KM,
    GOOD_MAX_MINUTES,
    GOOD_RATING_MIN,
    LOW_TRAFFIC_MAX_MULTIPLIER,
    MAX_ASTAR_NODES,
    OPEN_HORIZON_HOURS as _OPEN_HORIZON_HOURS,
    AStarTravelTimeAdapter,
    Assignment,
    LegFn,
    Order,
    Point,
    Rider,
    RoadFactorTravelTimeAdapter,
    TravelTimeProvider,
    astar_path,
    clamp as _clamp,
    haversine_km,
    path_distance_km,
    safe_float as _safe_float,
    safe_int as _safe_int,
)
from mobility_api.modules.intelligence.domain.m3.scoring import (
    direct_order_distance_km,
    estimate_minutes,
    incremental_cost,
    is_good_match,
    is_good_match_metrics as _is_good_match_metrics,
    order_points,
    rider_point,
    rider_rating,
    sort_orders_by_priority,
    urgency_penalty,
    urgency_penalty_values as _urgency_penalty_values,
)


from mobility_api.modules.intelligence.domain.m3.models import (
    BatchOptimizationResult,
    BatchRiderRoute,
    CandidateRider,
    DeliveryQuoteRequest,
    DeliveryQuoteResult,
    PlannedRouteStep,
    RiderAssignmentCandidate,
    RouteSchedule,
    RouteStop,
    ScheduledStop,
)
from mobility_api.modules.intelligence.domain.m3.vrptw import (
    BatchOrderItem as _BatchOrderItem,
    InsertionCandidate as _InsertionCandidate,
    batch_item_from_order_dict as _batch_item_from_order_dict,
    build_astar_route_steps as _build_astar_route_steps,
    build_order_stops as _build_order_stops,
    find_best_insertion as _find_best_insertion,
    ordered_insertions as _ordered_insertions,
    parse_datetime as _parse_datetime,
    remove_order_stops as _remove_order_stops,
    route_objective as _route_objective,
    route_order_ids as _route_order_ids,
    simulate_route as _simulate_route,
    solve_vrptw_batch as _solve_vrptw_batch,
    stops_from_quote_request as _stops_from_quote_request,
)


# ---------------------------------------------------------------------------
# Public Domain Optimizer Service (async, TravelTimeProvider-backed)
# ---------------------------------------------------------------------------


class DeliveryOptimizer:
    """Pure domain/application optimizer combining TravelTimeProvider, A*, and VRPTW."""

    def __init__(
        self,
        travel_times: TravelTimeProvider | None = None,
        *,
        traffic_multiplier: float = DEFAULT_TRAFFIC_MULTIPLIER,
        prefer_good_match: bool = True,
    ) -> None:
        self._travel_times: TravelTimeProvider = travel_times or AStarTravelTimeAdapter(
            traffic_multiplier=traffic_multiplier
        )
        self._traffic_multiplier = traffic_multiplier
        self._prefer_good_match = prefer_good_match

    async def _build_leg_cache(
        self,
        *,
        riders: Sequence[CandidateRider],
        extra_points: Sequence[GeoPoint],
    ) -> dict[tuple[GeoPoint, GeoPoint], tuple[int, float]]:
        cache: dict[tuple[GeoPoint, GeoPoint], tuple[int, float]] = {}

        async def _ensure_pair(origin: GeoPoint, dest: GeoPoint) -> None:
            key = (origin, dest)
            if key not in cache:
                sec = await self._travel_times.estimate_seconds(origin, dest)
                cache[key] = (sec, origin.haversine_km(dest))

        for rider in riders:
            pts: list[GeoPoint] = [rider.current_point]
            pts.extend(stop.point for stop in rider.active_stops)
            pts.extend(extra_points)
            unique_pts = list(dict.fromkeys(pts))
            for orig in unique_pts:
                for dst in unique_pts:
                    await _ensure_pair(orig, dst)

        return cache

    async def evaluate_window(
        self,
        *,
        request: DeliveryQuoteRequest,
        riders: list[CandidateRider],
    ) -> DeliveryQuoteResult:
        """Evaluate VRPTW insertion feasibility and rank riders for a delivery quote."""
        order_stops = _stops_from_quote_request(request)
        extra_pts = [s.point for s in order_stops]
        leg_cache = await self._build_leg_cache(riders=riders, extra_points=extra_pts)

        def _get_leg(origin: GeoPoint, dest: GeoPoint) -> tuple[int, float]:
            return leg_cache[(origin, dest)]

        promised_minutes = max(
            int(round((request.window_end - request.now).total_seconds() / 60.0)),
            0,
        )
        urgency_sec = _urgency_penalty_values(request.priority, promised_minutes) * 60.0

        feasible_riders: list[RiderAssignmentCandidate] = []
        for rider in riders:
            insertion = _find_best_insertion(
                rider=rider,
                base_stops=rider.active_stops,
                order_stops=order_stops,
                now=request.now,
                get_leg=_get_leg,
                urgency_sec=urgency_sec,
            )
            if insertion is None:
                continue

            good = _is_good_match_metrics(
                current=(rider.current_point.lat, rider.current_point.lng),
                pickup=(request.vendor_point.lat, request.vendor_point.lng),
                dropoff=(request.dropoff_point.lat, request.dropoff_point.lng),
                speed_kmph=rider.speed_kmph,
                rating=rider.average_rating,
                traffic_multiplier=self._traffic_multiplier,
            )
            route_steps = _build_astar_route_steps(
                start_point=rider.current_point,
                start_time=request.now,
                schedule=insertion.schedule,
            )
            feasible_riders.append(
                RiderAssignmentCandidate(
                    rider_id=rider.rider_id,
                    incremental_seconds=insertion.delta_travel_seconds,
                    eta_dropoff=insertion.eta_dropoff,
                    recent_jobs_today=rider.recent_jobs_today,
                    is_good_match=good,
                    vrptw_cost=insertion.vrptw_cost,
                    wait_seconds=insertion.dropoff_wait_seconds,
                    slack_seconds=insertion.dropoff_slack_seconds,
                    total_distance_km=round(insertion.schedule.total_distance_km, 3),
                    planned_stops=insertion.stops,
                    route_steps=route_steps,
                )
            )

        if not feasible_riders:
            return DeliveryQuoteResult(
                feasible=False,
                recommended_rider=None,
                ranked_riders=[],
                estimated_dropoff=None,
                reason="No rider with capacity can meet the requested delivery window",
            )

        has_good = self._prefer_good_match and any(r.is_good_match for r in feasible_riders)
        feasible_riders.sort(
            key=lambda r: (
                (not r.is_good_match) if has_good else False,
                r.vrptw_cost,
                r.incremental_seconds,
                r.recent_jobs_today,
                str(r.rider_id),
            )
        )
        best = feasible_riders[0]
        return DeliveryQuoteResult(
            feasible=True,
            recommended_rider=best,
            ranked_riders=feasible_riders,
            estimated_dropoff=best.eta_dropoff,
            reason=f"{len(feasible_riders)} feasible riders available",
        )

    async def optimize_batch(
        self,
        *,
        requests: Sequence[DeliveryQuoteRequest],
        riders: Sequence[CandidateRider],
        now: datetime | None = None,
        max_improvement_iters: int = 25,
    ) -> BatchOptimizationResult:
        """Optimize multi-order VRPTW routes across riders with A* step expansion."""
        ref_now = now or (requests[0].now if requests else datetime.now(UTC))
        extra_pts = [
            pt
            for req in requests
            for pt in (
                [req.prepay_cash_point, req.vendor_point, req.dropoff_point]
                if req.prepay_cash_point is not None
                else [req.vendor_point, req.dropoff_point]
            )
        ]
        # For inter-order routing, ensure all rider + order points are in the leg cache.
        all_pts = list(dict.fromkeys([*(r.current_point for r in riders), *extra_pts]))
        leg_cache: dict[tuple[GeoPoint, GeoPoint], tuple[int, float]] = {}
        for orig in all_pts:
            for dst in all_pts:
                if (orig, dst) not in leg_cache:
                    sec = await self._travel_times.estimate_seconds(orig, dst)
                    leg_cache[(orig, dst)] = (sec, orig.haversine_km(dst))

        items = [
            _BatchOrderItem(
                order_id=req.order_id,
                stops=_stops_from_quote_request(req),
                pickup=(req.vendor_point.lat, req.vendor_point.lng),
                dropoff=(req.dropoff_point.lat, req.dropoff_point.lng),
                priority=req.priority,
                promised_minutes=max(
                    int(round((req.window_end - ref_now).total_seconds() / 60.0)),
                    0,
                ),
                earliest_ready=req.now + timedelta(minutes=max(req.prep_minutes, 0)),
                latest_dropoff=req.window_end,
                direct_km=req.vendor_point.haversine_km(req.dropoff_point),
                urgency_sec=_urgency_penalty_values(
                    req.priority,
                    max(int(round((req.window_end - ref_now).total_seconds() / 60.0)), 0),
                )
                * 60.0,
            )
            for req in requests
        ]

        routes_map, schedules_map, unassigned = _solve_vrptw_batch(
            items=items,
            riders=list(riders),
            now=ref_now,
            get_leg_for_rider=lambda _r: lambda a, b: leg_cache[(a, b)],
            traffic_multiplier=self._traffic_multiplier,
            prefer_good_match=self._prefer_good_match,
            max_improvement_iters=max_improvement_iters,
        )

        rider_by_id = {r.rider_id: r for r in riders}
        planned_routes: list[BatchRiderRoute] = []
        for rid, stops in routes_map.items():
            if not stops or rid not in schedules_map:
                continue
            rider = rider_by_id[rid]
            sched = schedules_map[rid]
            steps = _build_astar_route_steps(
                start_point=rider.current_point,
                start_time=ref_now,
                schedule=sched,
            )
            planned_routes.append(
                BatchRiderRoute(
                    rider_id=rid,
                    rider_name=rider.name,
                    order_ids=_route_order_ids(stops),
                    stops=stops,
                    schedule=sched,
                    route_steps=steps,
                )
            )

        planned_routes.sort(key=lambda r: r.schedule.total_duration_seconds)
        return BatchOptimizationResult(
            routes=tuple(planned_routes),
            unassigned_order_ids=tuple(u.order_id for u in unassigned),
        )


# ---------------------------------------------------------------------------
# Dict-based compatibility & batch API (original delivery_optimizer.py surface)
# ---------------------------------------------------------------------------


def _candidate_from_rider_dict(rider: Rider) -> CandidateRider:
    point = rider_point(rider)
    return CandidateRider(
        rider_id=rider.get("id"),
        current_point=GeoPoint(point[0], point[1]),
        active_load_units=max(_safe_int(rider.get("active_load_units"), 0), 0),
        capacity_units=max(_safe_int(rider.get("capacity"), 3), 1),
        recent_jobs_today=max(_safe_int(rider.get("recent_jobs_today"), 0), 0),
        speed_kmph=_safe_float(rider.get("speed_kmph"), DEFAULT_SPEED_KMPH),
        average_rating=rider_rating(rider),
        available=rider.get("available", True) is not False,
        name=str(rider.get("name") or ""),
    )


def _sync_astar_leg_fn(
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


def _assignment_dict_from_schedule(
    *,
    rider: Rider,
    candidate: CandidateRider,
    start_time: datetime,
    schedule: RouteSchedule,
    order_ids: Sequence[Any],
    feasible: bool = True,
) -> Assignment:
    steps = _build_astar_route_steps(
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

    candidates = [_candidate_from_rider_dict(r) for r in rider_dicts]
    rider_dict_by_id = {r.get("id"): r for r in rider_dicts}
    cand_by_id = {c.rider_id: c for c in candidates}

    items = [_batch_item_from_order_dict(dict(o), ref_time) for o in orders]
    if not items:
        return []

    dist_cache: dict[tuple[Point, Point], float] = {}
    routes_map, schedules_map, _ = _solve_vrptw_batch(
        items=items,
        riders=candidates,
        now=ref_time,
        get_leg_for_rider=lambda r: _sync_astar_leg_fn(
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
            _assignment_dict_from_schedule(
                rider=rider_dict_by_id[rid],
                candidate=cand_by_id[rid],
                start_time=ref_time,
                schedule=schedules_map[rid],
                order_ids=_route_order_ids(stops),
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
    candidate = _candidate_from_rider_dict(rider_copy)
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
    leg_fn = _sync_astar_leg_fn(
        speed_kmph=candidate.speed_kmph,
        traffic_multiplier=traffic_multiplier,
        cache=dist_cache,
    )
    items = [_batch_item_from_order_dict(o, ref_time) for o in order_list]

    routes_map, schedules_map, unassigned = _solve_vrptw_batch(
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
        return _assignment_dict_from_schedule(
            rider=rider_copy,
            candidate=candidate,
            start_time=ref_time,
            schedule=schedule,
            order_ids=_route_order_ids(stops),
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
                - _urgency_penalty_values(
                    remaining[idx].priority, remaining[idx].promised_minutes
                )
                * 0.05,
                0.0,
            ),
        )
        chosen = remaining.pop(best_idx)
        ordered_stops.extend(chosen.stops)
        cur_point = GeoPoint(chosen.dropoff[0], chosen.dropoff[1])

    fallback_schedule = _simulate_route(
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
    return _assignment_dict_from_schedule(
        rider=rider_copy,
        candidate=candidate,
        start_time=ref_time,
        schedule=fallback_schedule,
        order_ids=_route_order_ids(ordered_stops),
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
