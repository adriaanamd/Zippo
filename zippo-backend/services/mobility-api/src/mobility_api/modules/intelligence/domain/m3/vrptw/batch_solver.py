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
    remove_order_stops,
    route_objective,
    route_order_ids,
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


def _relocate_intra_route(
    *,
    routes: dict[UUID | str, tuple[RouteStop, ...]],
    schedules: dict[UUID | str, RouteSchedule],
    items_by_id: dict[UUID | str, BatchOrderItem],
    rider_by_id: dict[UUID | str, CandidateRider],
    leg_fns: dict[UUID | str, LegFn],
    now: datetime,
) -> bool:
    """Try reinserting each order inside the same rider's route to cut cost."""
    improved = False
    for rid, cur_stops in list(routes.items()):
        order_ids = route_order_ids(cur_stops)
        if len(order_ids) < 2 or rid not in schedules:
            continue
        r = rider_by_id[rid]
        cur_obj = route_objective(schedules[rid])
        for oid in order_ids:
            item = items_by_id.get(oid)
            if item is None:
                continue
            reduced = remove_order_stops(cur_stops, oid)
            reduced_sched = simulate_route(
                start_point=r.current_point,
                start_time=now,
                initial_load=r.active_load_units,
                capacity_units=max(r.capacity_units, 1),
                stops=reduced,
                get_leg=leg_fns[rid],
                shift_end=r.shift_end,
            )
            if reduced_sched is None:
                continue
            ins = find_best_insertion(
                rider=r,
                base_stops=reduced,
                order_stops=item.stops,
                now=now,
                get_leg=leg_fns[rid],
                urgency_sec=item.urgency_sec,
                base_schedule=reduced_sched,
            )
            if ins is not None and route_objective(ins.schedule) < cur_obj - 1e-6:
                routes[rid] = ins.stops
                schedules[rid] = ins.schedule
                improved = True
                break
    return improved


def _relocate_inter_route(
    *,
    routes: dict[UUID | str, tuple[RouteStop, ...]],
    schedules: dict[UUID | str, RouteSchedule],
    items_by_id: dict[UUID | str, BatchOrderItem],
    rider_by_id: dict[UUID | str, CandidateRider],
    leg_fns: dict[UUID | str, LegFn],
    now: datetime,
    traffic_multiplier: float,
    prefer_good_match: bool,
) -> bool:
    """Move an order to another rider when combined route objective drops."""
    for src_rid, src_stops in list(routes.items()):
        if src_rid not in schedules:
            continue
        src_rider = rider_by_id[src_rid]
        for oid in route_order_ids(src_stops):
            item = items_by_id.get(oid)
            if item is None:
                continue
            reduced_src = remove_order_stops(src_stops, oid)
            reduced_src_sched = simulate_route(
                start_point=src_rider.current_point,
                start_time=now,
                initial_load=src_rider.active_load_units,
                capacity_units=max(src_rider.capacity_units, 1),
                stops=reduced_src,
                get_leg=leg_fns[src_rid],
                shift_end=src_rider.shift_end,
            )
            if reduced_src_sched is None:
                continue

            src_anchor = reduced_src[-1].point if reduced_src else src_rider.current_point
            src_is_good = is_good_match_metrics(
                current=(src_anchor.lat, src_anchor.lng),
                pickup=item.pickup,
                dropoff=item.dropoff,
                speed_kmph=src_rider.speed_kmph,
                rating=src_rider.average_rating,
                traffic_multiplier=traffic_multiplier,
            )

            src_delta = route_objective(schedules[src_rid]) - route_objective(reduced_src_sched)
            best_dst: tuple[UUID | str, InsertionCandidate, float] | None = None
            for dst_rid in routes:
                if dst_rid == src_rid or dst_rid not in schedules:
                    continue
                dst_rider = rider_by_id[dst_rid]
                if prefer_good_match and src_is_good:
                    dst_anchor = (
                        routes[dst_rid][-1].point
                        if routes[dst_rid]
                        else dst_rider.current_point
                    )
                    dst_is_good = is_good_match_metrics(
                        current=(dst_anchor.lat, dst_anchor.lng),
                        pickup=item.pickup,
                        dropoff=item.dropoff,
                        speed_kmph=dst_rider.speed_kmph,
                        rating=dst_rider.average_rating,
                        traffic_multiplier=traffic_multiplier,
                    )
                    if not dst_is_good:
                        continue
                ins = find_best_insertion(
                    rider=dst_rider,
                    base_stops=routes[dst_rid],
                    order_stops=item.stops,
                    now=now,
                    get_leg=leg_fns[dst_rid],
                    urgency_sec=item.urgency_sec,
                    base_schedule=schedules[dst_rid],
                )
                if ins is None:
                    continue
                dst_delta = route_objective(ins.schedule) - route_objective(schedules[dst_rid])
                net_change = dst_delta - src_delta
                if net_change < -1e-6 and (best_dst is None or net_change < best_dst[2]):
                    best_dst = (dst_rid, ins, net_change)

            if best_dst is not None:
                dst_rid, dst_ins, _ = best_dst
                routes[src_rid] = reduced_src
                schedules[src_rid] = reduced_src_sched
                routes[dst_rid] = dst_ins.stops
                schedules[dst_rid] = dst_ins.schedule
                return True
    return False


def _rescue_unassigned(
    *,
    unassigned: list[BatchOrderItem],
    available_riders: list[CandidateRider],
    routes: dict[UUID | str, tuple[RouteStop, ...]],
    schedules: dict[UUID | str, RouteSchedule],
    items_by_id: dict[UUID | str, BatchOrderItem],
    rider_by_id: dict[UUID | str, CandidateRider],
    leg_fns: dict[UUID | str, LegFn],
    now: datetime,
    traffic_multiplier: float,
    prefer_good_match: bool,
) -> list[BatchOrderItem]:
    """Phase 3: attempt 1-step relocate to rescue previously unassigned orders."""
    still_unassigned: list[BatchOrderItem] = []
    for u_item in unassigned:
        rescued = False
        for src_rid, src_stops in list(routes.items()):
            if src_rid not in schedules or not src_stops:
                continue
            src_rider = rider_by_id[src_rid]
            for oid in route_order_ids(src_stops):
                moved_item = items_by_id.get(oid)
                if moved_item is None:
                    continue
                reduced_src = remove_order_stops(src_stops, oid)
                reduced_src_sched = simulate_route(
                    start_point=src_rider.current_point,
                    start_time=now,
                    initial_load=src_rider.active_load_units,
                    capacity_units=max(src_rider.capacity_units, 1),
                    stops=reduced_src,
                    get_leg=leg_fns[src_rid],
                    shift_end=src_rider.shift_end,
                )
                if reduced_src_sched is None:
                    continue
                fit_u = find_best_insertion(
                    rider=src_rider,
                    base_stops=reduced_src,
                    order_stops=u_item.stops,
                    now=now,
                    get_leg=leg_fns[src_rid],
                    urgency_sec=u_item.urgency_sec,
                    base_schedule=reduced_src_sched,
                )
                if fit_u is None:
                    continue
                reloc = _try_insert_best(
                    item=moved_item,
                    available_riders=available_riders,
                    routes=routes,
                    schedules=schedules,
                    leg_fns=leg_fns,
                    now=now,
                    traffic_multiplier=traffic_multiplier,
                    prefer_good_match=prefer_good_match,
                    excluded_rider_id=src_rid,
                )
                if reloc is None:
                    continue
                dst_rid, dst_ins = reloc
                routes[src_rid] = fit_u.stops
                schedules[src_rid] = fit_u.schedule
                routes[dst_rid] = dst_ins.stops
                schedules[dst_rid] = dst_ins.schedule
                rescued = True
                break
            if rescued:
                break
        if not rescued:
            still_unassigned.append(u_item)
    return still_unassigned


def solve_vrptw_batch(
    *,
    items: list[BatchOrderItem],
    riders: list[CandidateRider],
    now: datetime,
    get_leg_for_rider: Callable[[CandidateRider], LegFn],
    traffic_multiplier: float,
    prefer_good_match: bool = True,
    max_improvement_iters: int = 25,
) -> tuple[
    dict[UUID | str, tuple[RouteStop, ...]],
    dict[UUID | str, RouteSchedule],
    list[BatchOrderItem],
]:
    """Construct VRPTW routes and refine them with intra/inter-route relocate & rescue."""
    available_riders = [r for r in riders if r.available]
    if not available_riders:
        return {}, {}, list(items)

    items_by_id: dict[UUID | str, BatchOrderItem] = {item.order_id: item for item in items}
    rider_by_id: dict[UUID | str, CandidateRider] = {r.rider_id: r for r in available_riders}
    leg_fns: dict[UUID | str, LegFn] = {r.rider_id: get_leg_for_rider(r) for r in available_riders}

    routes, schedules, unassigned = _construct_initial_routes(
        items=items,
        available_riders=available_riders,
        leg_fns=leg_fns,
        now=now,
        traffic_multiplier=traffic_multiplier,
        prefer_good_match=prefer_good_match,
    )

    for _ in range(max_improvement_iters):
        improved_intra = _relocate_intra_route(
            routes=routes,
            schedules=schedules,
            items_by_id=items_by_id,
            rider_by_id=rider_by_id,
            leg_fns=leg_fns,
            now=now,
        )
        improved_inter = _relocate_inter_route(
            routes=routes,
            schedules=schedules,
            items_by_id=items_by_id,
            rider_by_id=rider_by_id,
            leg_fns=leg_fns,
            now=now,
            traffic_multiplier=traffic_multiplier,
            prefer_good_match=prefer_good_match,
        )
        if not improved_intra and not improved_inter:
            break

    if unassigned:
        unassigned = _rescue_unassigned(
            unassigned=unassigned,
            available_riders=available_riders,
            routes=routes,
            schedules=schedules,
            items_by_id=items_by_id,
            rider_by_id=rider_by_id,
            leg_fns=leg_fns,
            now=now,
            traffic_multiplier=traffic_multiplier,
            prefer_good_match=prefer_good_match,
        )

    return routes, schedules, unassigned
