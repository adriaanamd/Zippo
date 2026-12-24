"""Point accessors, travel-time estimates, urgency penalties, and match heuristics."""

from __future__ import annotations

from collections.abc import Iterable

from mobility_api.modules.intelligence.domain.m3.routing.constants import (
    DEFAULT_SERVICE_MINUTES,
    DEFAULT_SPEED_KMPH,
    DEFAULT_TRAFFIC_MULTIPLIER,
    GOOD_DISTANCE_KM,
    GOOD_MAX_MINUTES,
    GOOD_RATING_MIN,
    LOW_TRAFFIC_MAX_MULTIPLIER,
)
from mobility_api.modules.intelligence.domain.m3.routing.geo import (
    Order,
    Point,
    Rider,
    haversine_km,
    safe_float,
    safe_int,
)


def order_points(order: Order) -> tuple[Point, Point]:
    pickup = (safe_float(order.get("pickup_lat")), safe_float(order.get("pickup_lng")))
    dropoff = (safe_float(order.get("dropoff_lat")), safe_float(order.get("dropoff_lng")))
    return pickup, dropoff


def rider_point(rider: Rider) -> Point:
    return (safe_float(rider.get("current_lat")), safe_float(rider.get("current_lng")))


def rider_rating(rider: Rider) -> float:
    raw = rider.get("average_rating")
    if raw is None or raw == "":
        raw = rider.get("rating")
    return safe_float(raw, 0.0)


def direct_order_distance_km(order: Order) -> float:
    pickup, dropoff = order_points(order)
    return haversine_km(pickup, dropoff)


def estimate_minutes(
    distance_km: float,
    speed_kmph: float = DEFAULT_SPEED_KMPH,
    traffic_multiplier: float = DEFAULT_TRAFFIC_MULTIPLIER,
    service_minutes: float = DEFAULT_SERVICE_MINUTES,
) -> float:
    """Estimate travel plus service time in minutes."""
    speed = max(speed_kmph, 1.0)
    travel_minutes = (distance_km / speed) * 60.0 * max(traffic_multiplier, 0.1)
    return travel_minutes + service_minutes


def urgency_penalty_values(priority: int, promised_minutes: int) -> float:
    penalty = priority * 0.20
    if promised_minutes and promised_minutes <= 30:
        penalty += 0.25
    return penalty


def urgency_penalty(order: Order) -> float:
    """Small negative cost for urgent orders so they get selected earlier."""
    return urgency_penalty_values(
        safe_int(order.get("priority"), 0),
        safe_int(order.get("promised_minutes"), 0),
    )


def incremental_cost(
    rider: Rider,
    order: Order,
    rider_current_point: Point | None = None,
    traffic_multiplier: float = DEFAULT_TRAFFIC_MULTIPLIER,
) -> float:
    """Estimate cost (minutes) of assigning an order to a rider, adjusted for urgency."""
    current = rider_current_point or rider_point(rider)
    pickup, dropoff = order_points(order)
    distance = haversine_km(current, pickup) + haversine_km(pickup, dropoff)
    speed = safe_float(rider.get("speed_kmph"), DEFAULT_SPEED_KMPH)
    minutes = estimate_minutes(distance, speed_kmph=speed, traffic_multiplier=traffic_multiplier)
    return max(minutes - urgency_penalty(order), 0.0)


def is_good_match_metrics(
    *,
    current: Point,
    pickup: Point,
    dropoff: Point,
    speed_kmph: float,
    rating: float,
    traffic_multiplier: float,
) -> bool:
    """Evaluate original 'goods' match criteria shared across dict & domain models."""
    to_pickup = haversine_km(current, pickup)
    to_dropoff = haversine_km(current, dropoff)
    if to_pickup > GOOD_DISTANCE_KM or to_dropoff > GOOD_DISTANCE_KM:
        return False
    if traffic_multiplier > LOW_TRAFFIC_MAX_MULTIPLIER:
        return False
    if rating < GOOD_RATING_MIN:
        return False

    total_distance = to_pickup + haversine_km(pickup, dropoff)
    minutes = estimate_minutes(
        total_distance,
        speed_kmph=speed_kmph,
        traffic_multiplier=traffic_multiplier,
    )
    return minutes <= GOOD_MAX_MINUTES


def is_good_match(
    rider: Rider,
    order: Order,
    traffic_multiplier: float,
    rider_current_point: Point | None = None,
) -> bool:
    """Business logic for a 'goods' match."""
    current = rider_current_point or rider_point(rider)
    pickup, dropoff = order_points(order)
    return is_good_match_metrics(
        current=current,
        pickup=pickup,
        dropoff=dropoff,
        speed_kmph=safe_float(rider.get("speed_kmph"), DEFAULT_SPEED_KMPH),
        rating=rider_rating(rider),
        traffic_multiplier=traffic_multiplier,
    )


def sort_orders_by_priority(orders: Iterable[Order]) -> list[Order]:
    """Urgent, closer-deadline orders go first."""
    return sorted(
        [dict(order) for order in orders],
        key=lambda order: (
            -safe_int(order.get("priority"), 0),
            safe_int(order.get("promised_minutes"), 10_000),
            direct_order_distance_km(order),
        ),
    )
