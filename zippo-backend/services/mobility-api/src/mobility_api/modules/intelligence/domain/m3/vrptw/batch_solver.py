"""VRPTW batch solver: construction, local search, and unassigned order rescue."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from uuid import UUID

from mobility_api.modules.intelligence.domain.m3.models import (
    CandidateRider,
    RouteSchedule,
    RouteStop,
)
from mobility_api.modules.intelligence.domain.m3.routing.geo import LegFn
from mobility_api.modules.intelligence.domain.m3.scoring.heuristics import is_good_match_metrics
from mobility_api.modules.intelligence.domain.m3.vrptw.simulation import (
    InsertionCandidate,
    find_best_insertion,
    simulate_route,
)
from mobility_api.modules.intelligence.domain.m3.vrptw.stop_builders import BatchOrderItem


def _try_insert_best(
    *,
    item: BatchOrderItem,
    available_riders: list[CandidateRider],
    routes: dict[UUID | str, tuple[RouteStop, ...]],
    schedules: dict[UUID | str, RouteSchedule],
    leg_fns: dict[UUID | str, LegFn],
    now: datetime,
    traffic_multiplier: float,
    prefer_good_match: bool,
    excluded_rider_id: UUID | str | None = None,
) -> tuple[UUID | str, InsertionCandidate] | None:
    good_candidates: list[
        tuple[tuple[float, int, int, str], UUID | str, InsertionCandidate]
    ] = []
    all_candidates: list[
        tuple[tuple[float, int, int, str], UUID | str, InsertionCandidate]
    ] = []

    for r in available_riders:
        if r.rider_id == excluded_rider_id or r.rider_id not in schedules:
            continue
        ins = find_best_insertion(
            rider=r,
            base_stops=routes[r.rider_id],
            order_stops=item.stops,
            now=now,
            get_leg=leg_fns[r.rider_id],
            urgency_sec=item.urgency_sec,
            base_schedule=schedules[r.rider_id],
        )
        if ins is None:
            continue

        anchor = routes[r.rider_id][-1].point if routes[r.rider_id] else r.current_point
        good = is_good_match_metrics(
            current=(anchor.lat, anchor.lng),
            pickup=item.pickup,
            dropoff=item.dropoff,
            speed_kmph=r.speed_kmph,
            rating=r.average_rating,
            traffic_multiplier=traffic_multiplier,
        )
        rank_key = (
            ins.vrptw_cost,
            ins.delta_travel_seconds,
            r.recent_jobs_today,
            str(r.rider_id),
        )
        entry = (rank_key, r.rider_id, ins)
        all_candidates.append(entry)
        if good:
            good_candidates.append(entry)

    pool = good_candidates if (prefer_good_match and good_candidates) else all_candidates
    if not pool:
        return None
    pool.sort(key=lambda row: row[0])
    _, chosen_rid, chosen_ins = pool[0]
    return chosen_rid, chosen_ins


def _construct_initial_routes(
    *,
    items: list[BatchOrderItem],
    available_riders: list[CandidateRider],
    leg_fns: dict[UUID | str, LegFn],
    now: datetime,
    traffic_multiplier: float,
    prefer_good_match: bool,
) -> tuple[
    dict[UUID | str, tuple[RouteStop, ...]],
    dict[UUID | str, RouteSchedule],
    list[BatchOrderItem],
]:
    """Phase 1: priority + time-window cheapest insertion construction."""
    routes: dict[UUID | str, tuple[RouteStop, ...]] = {
        r.rider_id: tuple(r.active_stops) for r in available_riders
    }
    schedules: dict[UUID | str, RouteSchedule] = {}
    for r in available_riders:
        sched = simulate_route(
            start_point=r.current_point,
            start_time=now,
            initial_load=r.active_load_units,
            capacity_units=max(r.capacity_units, 1),
            stops=routes[r.rider_id],
            get_leg=leg_fns[r.rider_id],
            shift_end=r.shift_end,
        )
        if sched is not None:
            schedules[r.rider_id] = sched

    sorted_items = sorted(
        items,
        key=lambda it: (-it.priority, it.latest_dropoff, it.earliest_ready, it.direct_km),
    )

    unassigned: list[BatchOrderItem] = []
    for item in sorted_items:
        picked = _try_insert_best(
            item=item,
            available_riders=available_riders,
            routes=routes,
            schedules=schedules,
            leg_fns=leg_fns,
            now=now,
            traffic_multiplier=traffic_multiplier,
            prefer_good_match=prefer_good_match,
        )
        if picked is None:
            unassigned.append(item)
            continue
        rid, ins = picked
        routes[rid] = ins.stops
        schedules[rid] = ins.schedule

    return routes, schedules, unassigned
