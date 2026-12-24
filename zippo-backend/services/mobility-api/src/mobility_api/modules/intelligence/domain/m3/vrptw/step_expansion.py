"""A* waypoint expansion for scheduled VRPTW routes."""

from __future__ import annotations

from datetime import datetime, timedelta

from zippo_shared.domain.value_objects import GeoPoint

from mobility_api.modules.intelligence.domain.m3.models import PlannedRouteStep, RouteSchedule
from mobility_api.modules.intelligence.domain.m3.routing.astar import astar_path, path_distance_km
from mobility_api.modules.intelligence.domain.m3.routing.geo import haversine_km


def build_astar_route_steps(
    *,
    start_point: GeoPoint,
    start_time: datetime,
    schedule: RouteSchedule,
) -> tuple[PlannedRouteStep, ...]:
    """Expand each VRPTW leg into bounded A* waypoints with per-step timing telemetry."""
    steps: list[PlannedRouteStep] = []
    prev_point = start_point
    prev_departure = start_time

    for sched_stop in schedule.stops:
        stop = sched_stop.stop
        leg_path = astar_path(
            (prev_point.lat, prev_point.lng),
            (stop.point.lat, stop.point.lng),
        )
        leg_path_km = path_distance_km(leg_path)
        travel_sec = sched_stop.leg_travel_seconds

        if len(leg_path) >= 2:
            elapsed_sec = 0.0
            for path_idx in range(1, len(leg_path)):
                seg_start = leg_path[path_idx - 1]
                seg_end = leg_path[path_idx]
                segment_km = haversine_km(seg_start, seg_end)
                is_terminal = path_idx == len(leg_path) - 1

                if leg_path_km > 0:
                    seg_travel_sec = travel_sec * (segment_km / leg_path_km)
                else:
                    seg_travel_sec = travel_sec / (len(leg_path) - 1)
                elapsed_sec += seg_travel_sec
                step_sec = seg_travel_sec + (stop.service_seconds if is_terminal else 0.0)
                step_eta = (
                    sched_stop.service_start
                    if is_terminal
                    else prev_departure + timedelta(seconds=elapsed_sec)
                )

                steps.append(
                    PlannedRouteStep(
                        order_id=stop.order_id,
                        action=stop.action if is_terminal else "route",
                        point=GeoPoint(seg_end[0], seg_end[1]),
                        distance_from_previous_km=segment_km,
                        estimated_minutes_from_previous=step_sec / 60.0,
                        eta=step_eta,
                        wait_seconds=sched_stop.wait_seconds if is_terminal else 0,
                        slack_seconds=sched_stop.slack_seconds if is_terminal else 0,
                        load_after=sched_stop.load_after,
                    )
                )
        else:
            steps.append(
                PlannedRouteStep(
                    order_id=stop.order_id,
                    action=stop.action,
                    point=stop.point,
                    distance_from_previous_km=sched_stop.leg_distance_km,
                    estimated_minutes_from_previous=(travel_sec + stop.service_seconds) / 60.0,
                    eta=sched_stop.service_start,
                    wait_seconds=sched_stop.wait_seconds,
                    slack_seconds=sched_stop.slack_seconds,
                    load_after=sched_stop.load_after,
                )
            )

        prev_point = stop.point
        prev_departure = sched_stop.departure

    return tuple(steps)
