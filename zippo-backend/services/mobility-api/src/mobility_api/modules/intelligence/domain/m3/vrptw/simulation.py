"""VRPTW route timing simulation, precedence-preserving insertion, and route helpers."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID

from zippo_shared.domain.value_objects import GeoPoint

from mobility_api.modules.intelligence.domain.m3.models import (
    CandidateRider,
    RouteSchedule,
    RouteStop,
    ScheduledStop,
)
from mobility_api.modules.intelligence.domain.m3.routing.constants import DEFAULT_WAIT_WEIGHT
from mobility_api.modules.intelligence.domain.m3.routing.geo import LegFn


@dataclass(frozen=True, slots=True)
class InsertionCandidate:
    """Feasible VRPTW stop sequence produced by inserting one order's stops."""

    stops: tuple[RouteStop, ...]
    schedule: RouteSchedule
    delta_travel_seconds: int
    delta_wait_seconds: int
    vrptw_cost: float
    eta_dropoff: datetime
    dropoff_wait_seconds: int
    dropoff_slack_seconds: int


def simulate_route(
    *,
    start_point: GeoPoint,
    start_time: datetime,
    initial_load: int,
    capacity_units: int,
    stops: Sequence[RouteStop],
    get_leg: LegFn,
    shift_end: datetime | None = None,
) -> RouteSchedule | None:
    """Simulate a VRPTW stop sequence; return None if capacity or time windows fail."""
    if initial_load < 0 or initial_load > capacity_units:
        return None

    cur_point = start_point
    cur_time = start_time
    cur_load = initial_load
    total_travel_sec = 0
    total_wait_sec = 0
    total_dist_km = 0.0
    min_slack_sec: int | None = None
    scheduled: list[ScheduledStop] = []

    for stop in stops:
        travel_sec, dist_km = get_leg(cur_point, stop.point)
        arrival = cur_time + timedelta(seconds=travel_sec)
        if arrival > stop.latest:
            return None

        service_start = max(arrival, stop.earliest)
        if service_start > stop.latest:
            return None

        wait_sec = max(0, int((service_start - arrival).total_seconds()))
        slack_sec = int((stop.latest - service_start).total_seconds())
        departure = service_start + timedelta(seconds=stop.service_seconds)
        if shift_end is not None and departure > shift_end:
            return None

        cur_load += stop.load_delta
        if cur_load < 0 or cur_load > capacity_units:
            return None

        scheduled.append(
            ScheduledStop(
                stop=stop,
                arrival=arrival,
                service_start=service_start,
                departure=departure,
                wait_seconds=wait_sec,
                slack_seconds=slack_sec,
                load_after=cur_load,
                leg_travel_seconds=travel_sec,
                leg_distance_km=dist_km,
            )
        )
        total_travel_sec += travel_sec
        total_wait_sec += wait_sec
        total_dist_km += dist_km
        min_slack_sec = slack_sec if min_slack_sec is None else min(min_slack_sec, slack_sec)
        cur_point = stop.point
        cur_time = departure

    total_duration_sec = max(0, int((cur_time - start_time).total_seconds()))
    return RouteSchedule(
        stops=tuple(scheduled),
        total_travel_seconds=total_travel_sec,
        total_wait_seconds=total_wait_sec,
        total_duration_seconds=total_duration_sec,
        total_distance_km=total_dist_km,
        min_slack_seconds=min_slack_sec if min_slack_sec is not None else 0,
    )


def ordered_insertions(
    base: tuple[RouteStop, ...],
    to_insert: tuple[RouteStop, ...],
    min_idx: int = 0,
) -> Iterable[tuple[RouteStop, ...]]:
    """Yield every precedence-preserving insertion of `to_insert` into `base`."""
    if not to_insert:
        yield base
        return
    first, rest = to_insert[0], to_insert[1:]
    for idx in range(min_idx, len(base) + 1):
        updated = base[:idx] + (first,) + base[idx:]
        yield from ordered_insertions(updated, rest, idx + 1)


def find_best_insertion(
    *,
    rider: CandidateRider,
    base_stops: tuple[RouteStop, ...],
    order_stops: tuple[RouteStop, ...],
    now: datetime,
    get_leg: LegFn,
    urgency_sec: float = 0.0,
    wait_weight: float = DEFAULT_WAIT_WEIGHT,
    base_schedule: RouteSchedule | None = None,
) -> InsertionCandidate | None:
    """Find minimum-cost VRPTW insertion of `order_stops` into `base_stops`."""
    if not rider.available:
        return None

    capacity = max(rider.capacity_units, 1)
    if base_schedule is None:
        base_schedule = simulate_route(
            start_point=rider.current_point,
            start_time=now,
            initial_load=rider.active_load_units,
            capacity_units=capacity,
            stops=base_stops,
            get_leg=get_leg,
            shift_end=rider.shift_end,
        )
        if base_schedule is None:
            return None

    target_order_id = order_stops[-1].order_id
    best: InsertionCandidate | None = None
    best_key: tuple[float, int, int, datetime] | None = None

    for candidate_stops in ordered_insertions(base_stops, order_stops):
        schedule = simulate_route(
            start_point=rider.current_point,
            start_time=now,
            initial_load=rider.active_load_units,
            capacity_units=capacity,
            stops=candidate_stops,
            get_leg=get_leg,
            shift_end=rider.shift_end,
        )
        if schedule is None:
            continue

        dropoff_sched = next(
            s
            for s in reversed(schedule.stops)
            if s.stop.order_id == target_order_id and s.stop.action == "dropoff"
        )
        delta_travel = schedule.total_travel_seconds - base_schedule.total_travel_seconds
        delta_wait = schedule.total_wait_seconds - base_schedule.total_wait_seconds
        vrptw_cost = max(delta_travel + wait_weight * delta_wait - urgency_sec, 0.0)
        cand_key = (
            vrptw_cost,
            delta_travel,
            schedule.total_wait_seconds,
            dropoff_sched.service_start,
        )

        if best_key is None or cand_key < best_key:
            best_key = cand_key
            best = InsertionCandidate(
                stops=candidate_stops,
                schedule=schedule,
                delta_travel_seconds=delta_travel,
                delta_wait_seconds=delta_wait,
                vrptw_cost=vrptw_cost,
                eta_dropoff=dropoff_sched.service_start,
                dropoff_wait_seconds=dropoff_sched.wait_seconds,
                dropoff_slack_seconds=dropoff_sched.slack_seconds,
            )

    return best


def route_objective(schedule: RouteSchedule, wait_weight: float = DEFAULT_WAIT_WEIGHT) -> float:
    return schedule.total_travel_seconds + wait_weight * schedule.total_wait_seconds


def remove_order_stops(
    stops: tuple[RouteStop, ...],
    order_id: UUID | str,
) -> tuple[RouteStop, ...]:
    return tuple(s for s in stops if s.order_id != order_id)


def route_order_ids(stops: Sequence[RouteStop]) -> tuple[UUID | str, ...]:
    seen: list[UUID | str] = []
    for stop in stops:
        if stop.order_id not in seen:
            seen.append(stop.order_id)
    return tuple(seen)
