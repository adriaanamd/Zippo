"""Public async DeliveryOptimizer domain service backed by TravelTimeProvider."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime, timedelta

from zippo_shared.domain.value_objects import GeoPoint

from mobility_api.modules.intelligence.domain.m3.models import (
    BatchOptimizationResult,
    BatchRiderRoute,
    CandidateRider,
    DeliveryQuoteRequest,
    DeliveryQuoteResult,
    RiderAssignmentCandidate,
)
from mobility_api.modules.intelligence.domain.m3.routing.constants import DEFAULT_TRAFFIC_MULTIPLIER
from mobility_api.modules.intelligence.domain.m3.routing.travel_time import (
    AStarTravelTimeAdapter,
    TravelTimeProvider,
)
from mobility_api.modules.intelligence.domain.m3.scoring.heuristics import (
    is_good_match_metrics,
    urgency_penalty_values,
)
from mobility_api.modules.intelligence.domain.m3.vrptw.batch_solver import solve_vrptw_batch
from mobility_api.modules.intelligence.domain.m3.vrptw.simulation import (
    find_best_insertion,
    route_order_ids,
)
from mobility_api.modules.intelligence.domain.m3.vrptw.step_expansion import build_astar_route_steps
from mobility_api.modules.intelligence.domain.m3.vrptw.stop_builders import (
    BatchOrderItem,
    stops_from_quote_request,
)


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
        order_stops = stops_from_quote_request(request)
        extra_pts = [s.point for s in order_stops]
        leg_cache = await self._build_leg_cache(riders=riders, extra_points=extra_pts)

        def _get_leg(origin: GeoPoint, dest: GeoPoint) -> tuple[int, float]:
            return leg_cache[(origin, dest)]

        promised_minutes = max(
            int(round((request.window_end - request.now).total_seconds() / 60.0)),
            0,
        )
        urgency_sec = urgency_penalty_values(request.priority, promised_minutes) * 60.0

        feasible_riders: list[RiderAssignmentCandidate] = []
        for rider in riders:
            insertion = find_best_insertion(
                rider=rider,
                base_stops=rider.active_stops,
                order_stops=order_stops,
                now=request.now,
                get_leg=_get_leg,
                urgency_sec=urgency_sec,
            )
            if insertion is None:
                continue

            good = is_good_match_metrics(
                current=(rider.current_point.lat, rider.current_point.lng),
                pickup=(request.vendor_point.lat, request.vendor_point.lng),
                dropoff=(request.dropoff_point.lat, request.dropoff_point.lng),
                speed_kmph=rider.speed_kmph,
                rating=rider.average_rating,
                traffic_multiplier=self._traffic_multiplier,
            )
            route_steps = build_astar_route_steps(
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
        all_pts = list(dict.fromkeys([*(r.current_point for r in riders), *extra_pts]))
        leg_cache: dict[tuple[GeoPoint, GeoPoint], tuple[int, float]] = {}
        for orig in all_pts:
            for dst in all_pts:
                if (orig, dst) not in leg_cache:
                    sec = await self._travel_times.estimate_seconds(orig, dst)
                    leg_cache[(orig, dst)] = (sec, orig.haversine_km(dst))

        items = [
            BatchOrderItem(
                order_id=req.order_id,
                stops=stops_from_quote_request(req),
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
                urgency_sec=urgency_penalty_values(
                    req.priority,
                    max(int(round((req.window_end - ref_now).total_seconds() / 60.0)), 0),
                )
                * 60.0,
            )
            for req in requests
        ]

        routes_map, schedules_map, unassigned = solve_vrptw_batch(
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
            steps = build_astar_route_steps(
                start_point=rider.current_point,
                start_time=ref_now,
                schedule=sched,
            )
            planned_routes.append(
                BatchRiderRoute(
                    rider_id=rid,
                    rider_name=rider.name,
                    order_ids=route_order_ids(stops),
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
