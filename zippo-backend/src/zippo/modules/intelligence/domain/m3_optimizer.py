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

import math
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from heapq import heappop, heappush
from typing import Any, Protocol
from uuid import UUID

from zippo.shared.domain.value_objects import GeoPoint

Point = tuple[float, float]
Order = dict[str, Any]
Rider = dict[str, Any]
Assignment = dict[str, Any]
LegFn = Callable[[GeoPoint, GeoPoint], tuple[int, float]]

EARTH_RADIUS_KM = 6371.0088
DEFAULT_SPEED_KMPH = 22.0
DEFAULT_SERVICE_MINUTES = 4.0
DEFAULT_PICKUP_SERVICE_MINUTES = 1.0
DEFAULT_PREPAY_SERVICE_SECONDS = 180
DEFAULT_TRAFFIC_MULTIPLIER = 1.15
GOOD_DISTANCE_KM = 1.4
GOOD_MAX_MINUTES = 15.0
GOOD_RATING_MIN = 4.5
LOW_TRAFFIC_MAX_MULTIPLIER = 1.20

# A* configuration: keep grid bounded so route search stays fast and predictable.
MAX_ASTAR_NODES = 12_000
ASTAR_PADDING_DEG = 0.01
ASTAR_BASE_STEP_DEG = 0.0018
ASTAR_MAX_PATH_POINTS = 30

_OPEN_HORIZON_HOURS = 24
_DEFAULT_WAIT_WEIGHT = 0.1


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        if value is None or value == "":
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def _safe_int(value: Any, default: int = 0) -> int:
    try:
        if value is None or value == "":
            return default
        return int(value)
    except (TypeError, ValueError):
        return default


def _clamp(value: int, lower: int, upper: int) -> int:
    return max(lower, min(value, upper))


def haversine_km(a: Point, b: Point) -> float:
    """Great-circle distance between two lat/lng points."""
    lat1, lon1 = map(math.radians, a)
    lat2, lon2 = map(math.radians, b)
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(min(1.0, max(0.0, h))))


# ---------------------------------------------------------------------------
# Local geospatial grid A* pathfinder (original algorithm)
# ---------------------------------------------------------------------------


def _astar_grid(
    start: Point,
    goal: Point,
    base_step_deg: float = ASTAR_BASE_STEP_DEG,
    padding_deg: float = ASTAR_PADDING_DEG,
) -> tuple[float, float, float, int, int]:
    """Create a compact local grid for A*, returning (min_lat, min_lng, step_deg, rows, cols)."""
    min_lat = min(start[0], goal[0]) - padding_deg
    max_lat = max(start[0], goal[0]) + padding_deg
    min_lng = min(start[1], goal[1]) - padding_deg
    max_lng = max(start[1], goal[1]) + padding_deg

    step = max(base_step_deg, 0.0006)
    rows = max(int(math.ceil((max_lat - min_lat) / step)) + 1, 2)
    cols = max(int(math.ceil((max_lng - min_lng) / step)) + 1, 2)

    cell_count = rows * cols
    if cell_count > MAX_ASTAR_NODES:
        growth = math.sqrt(cell_count / MAX_ASTAR_NODES)
        step *= growth
        rows = max(int(math.ceil((max_lat - min_lat) / step)) + 1, 2)
        cols = max(int(math.ceil((max_lng - min_lng) / step)) + 1, 2)

    return min_lat, min_lng, step, rows, cols


def _idx_to_point(idx: tuple[int, int], min_lat: float, min_lng: float, step: float) -> Point:
    return min_lat + idx[0] * step, min_lng + idx[1] * step


def _point_to_idx(
    point: Point,
    min_lat: float,
    min_lng: float,
    step: float,
    rows: int,
    cols: int,
) -> tuple[int, int]:
    row = int(round((point[0] - min_lat) / step))
    col = int(round((point[1] - min_lng) / step))
    return _clamp(row, 0, rows - 1), _clamp(col, 0, cols - 1)


def _astar_neighbors(node: tuple[int, int], rows: int, cols: int) -> list[tuple[int, int]]:
    r, c = node
    neighbors: list[tuple[int, int]] = []
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            if dr == 0 and dc == 0:
                continue
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols:
                neighbors.append((nr, nc))
    return neighbors


def _reconstruct_astar_path(
    came_from: dict[tuple[int, int], tuple[int, int]],
    current: tuple[int, int],
) -> list[tuple[int, int]]:
    path = [current]
    while current in came_from:
        current = came_from[current]
        path.append(current)
    path.reverse()
    return path


def _downsample_path(path: list[Point], max_points: int = ASTAR_MAX_PATH_POINTS) -> list[Point]:
    if len(path) <= max_points:
        return path
    stride = max((len(path) - 1) // (max_points - 1), 1)
    sampled = [path[i] for i in range(0, len(path), stride)]
    if sampled[-1] != path[-1]:
        sampled.append(path[-1])
    return sampled


def astar_path(start: Point, goal: Point) -> list[Point]:
    """Compute an A* polyline between two coordinates on a local synthetic grid."""
    if start == goal:
        return [start]

    min_lat, min_lng, step, rows, cols = _astar_grid(start, goal)
    start_idx = _point_to_idx(start, min_lat, min_lng, step, rows, cols)
    goal_idx = _point_to_idx(goal, min_lat, min_lng, step, rows, cols)

    open_heap: list[tuple[float, float, tuple[int, int]]] = []
    came_from: dict[tuple[int, int], tuple[int, int]] = {}
    g_score: dict[tuple[int, int], float] = {start_idx: 0.0}

    heappush(open_heap, (haversine_km(start, goal), 0.0, start_idx))
    closed: set[tuple[int, int]] = set()
    iterations = 0
    max_iterations = rows * cols * 4

    while open_heap and iterations < max_iterations:
        iterations += 1
        _, current_g, current = heappop(open_heap)
        if current in closed:
            continue
        if current == goal_idx:
            idx_path = _reconstruct_astar_path(came_from, current)
            point_path = [_idx_to_point(idx, min_lat, min_lng, step) for idx in idx_path]
            if point_path:
                point_path[0] = start
                point_path[-1] = goal
            return _downsample_path(point_path)

        closed.add(current)
        current_point = _idx_to_point(current, min_lat, min_lng, step)

        for neighbor in _astar_neighbors(current, rows, cols):
            if neighbor in closed:
                continue
            neighbor_point = _idx_to_point(neighbor, min_lat, min_lng, step)
            tentative_g = current_g + haversine_km(current_point, neighbor_point)
            best_known = g_score.get(neighbor)
            if best_known is not None and tentative_g >= best_known:
                continue

            came_from[neighbor] = current
            g_score[neighbor] = tentative_g
            heuristic = haversine_km(neighbor_point, goal)
            heappush(open_heap, (tentative_g + heuristic, tentative_g, neighbor))

    return [start, goal]


def path_distance_km(path: Sequence[Point]) -> float:
    """Compute cumulative Haversine length of a polyline."""
    if len(path) < 2:
        return 0.0
    return sum(haversine_km(path[idx - 1], path[idx]) for idx in range(1, len(path)))


# ---------------------------------------------------------------------------
# Shared domain helpers & original scoring rules
# ---------------------------------------------------------------------------


def order_points(order: Order) -> tuple[Point, Point]:
    pickup = (_safe_float(order.get("pickup_lat")), _safe_float(order.get("pickup_lng")))
    dropoff = (_safe_float(order.get("dropoff_lat")), _safe_float(order.get("dropoff_lng")))
    return pickup, dropoff


def rider_point(rider: Rider) -> Point:
    return (_safe_float(rider.get("current_lat")), _safe_float(rider.get("current_lng")))


def rider_rating(rider: Rider) -> float:
    raw = rider.get("average_rating")
    if raw is None or raw == "":
        raw = rider.get("rating")
    return _safe_float(raw, 0.0)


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


def _urgency_penalty_values(priority: int, promised_minutes: int) -> float:
    penalty = priority * 0.20
    if promised_minutes and promised_minutes <= 30:
        penalty += 0.25
    return penalty


def urgency_penalty(order: Order) -> float:
    """Small negative cost for urgent orders so they get selected earlier."""
    return _urgency_penalty_values(
        _safe_int(order.get("priority"), 0),
        _safe_int(order.get("promised_minutes"), 0),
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
    speed = _safe_float(rider.get("speed_kmph"), DEFAULT_SPEED_KMPH)
    minutes = estimate_minutes(distance, speed_kmph=speed, traffic_multiplier=traffic_multiplier)
    return max(minutes - urgency_penalty(order), 0.0)


def _is_good_match_metrics(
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
    return _is_good_match_metrics(
        current=current,
        pickup=pickup,
        dropoff=dropoff,
        speed_kmph=_safe_float(rider.get("speed_kmph"), DEFAULT_SPEED_KMPH),
        rating=rider_rating(rider),
        traffic_multiplier=traffic_multiplier,
    )


def sort_orders_by_priority(orders: Iterable[Order]) -> list[Order]:
    """Urgent, closer-deadline orders go first."""
    return sorted(
        [dict(order) for order in orders],
        key=lambda order: (
            -_safe_int(order.get("priority"), 0),
            _safe_int(order.get("promised_minutes"), 10_000),
            direct_order_distance_km(order),
        ),
    )


# ---------------------------------------------------------------------------
# Hexagonal TravelTimeProvider port & adapters
# ---------------------------------------------------------------------------


class TravelTimeProvider(Protocol):
    """Hexagonal outbound port for road-network travel time estimation (PRD 7.4, 9.6)."""

    async def estimate_seconds(self, origin: GeoPoint, destination: GeoPoint) -> int: ...


class RoadFactorTravelTimeAdapter:
    """Deterministic road-network estimator for Olongapo pilot / offline tests.

    Uses Haversine distance * 1.38 urban road winding factor at 24 km/h average
    motorcycle speed plus a 2-minute intersection buffer.
    """

    def __init__(self, *, avg_speed_kmh: float = 24.0, winding_factor: float = 1.38) -> None:
        self._speed_kmh = avg_speed_kmh
        self._winding_factor = winding_factor

    async def estimate_seconds(self, origin: GeoPoint, destination: GeoPoint) -> int:
        road_km = origin.haversine_km(destination) * self._winding_factor
        travel_seconds = int((road_km / self._speed_kmh) * 3600)
        return max(180, travel_seconds + 120)


class AStarTravelTimeAdapter:
    """TravelTimeProvider combining local-grid A* path distance with traffic & speed."""

    def __init__(
        self,
        *,
        avg_speed_kmh: float = DEFAULT_SPEED_KMPH,
        traffic_multiplier: float = DEFAULT_TRAFFIC_MULTIPLIER,
        service_minutes: float = 0.0,
        min_seconds: int = 60,
    ) -> None:
        self._speed_kmh = max(avg_speed_kmh, 1.0)
        self._traffic_multiplier = max(traffic_multiplier, 0.1)
        self._service_minutes = max(service_minutes, 0.0)
        self._min_seconds = max(min_seconds, 0)

    def estimate_leg_sync(self, origin: GeoPoint, destination: GeoPoint) -> tuple[int, float]:
        """Compute (travel_seconds, astar_distance_km) synchronously."""
        path = astar_path((origin.lat, origin.lng), (destination.lat, destination.lng))
        dist_km = path_distance_km(path)
        minutes = estimate_minutes(
            dist_km,
            speed_kmph=self._speed_kmh,
            traffic_multiplier=self._traffic_multiplier,
            service_minutes=self._service_minutes,
        )
        seconds = 0 if origin == destination and self._service_minutes == 0 else int(
            round(minutes * 60.0)
        )
        return max(self._min_seconds, seconds), dist_km

    async def estimate_seconds(self, origin: GeoPoint, destination: GeoPoint) -> int:
        seconds, _ = self.estimate_leg_sync(origin, destination)
        return seconds


# ---------------------------------------------------------------------------
# VRPTW & Domain Optimizer Models
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class RouteStop:
    """Single precedence-ordered visit node on a VRPTW route."""

    order_id: UUID | str
    action: str  # "cash_collect" | "pickup" | "dropoff"
    point: GeoPoint
    earliest: datetime
    latest: datetime
    service_seconds: int
    load_delta: int
    priority: int = 0


@dataclass(frozen=True, slots=True)
class ScheduledStop:
    """Simulated timing and cumulative load after visiting a RouteStop."""

    stop: RouteStop
    arrival: datetime
    service_start: datetime
    departure: datetime
    wait_seconds: int
    slack_seconds: int
    load_after: int
    leg_travel_seconds: int
    leg_distance_km: float


@dataclass(frozen=True, slots=True)
class RouteSchedule:
    """Complete VRPTW schedule metrics for a sequence of stops."""

    stops: tuple[ScheduledStop, ...]
    total_travel_seconds: int
    total_wait_seconds: int
    total_duration_seconds: int
    total_distance_km: float
    min_slack_seconds: int


@dataclass(frozen=True, slots=True)
class PlannedRouteStep:
    """A* waypoint or terminal stop step for API/UI consumption."""

    order_id: UUID | str
    action: str  # "route" | "cash_collect" | "pickup" | "dropoff"
    point: GeoPoint
    distance_from_previous_km: float
    estimated_minutes_from_previous: float
    eta: datetime
    wait_seconds: int = 0
    slack_seconds: int = 0
    load_after: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "order_id": self.order_id,
            "action": self.action,
            "lat": self.point.lat,
            "lng": self.point.lng,
            "distance_from_previous_km": round(self.distance_from_previous_km, 3),
            "estimated_minutes_from_previous": round(self.estimated_minutes_from_previous, 2),
            "eta": self.eta.isoformat(),
            "wait_minutes": round(self.wait_seconds / 60.0, 2),
            "slack_minutes": round(self.slack_seconds / 60.0, 2),
            "load_after": self.load_after,
        }


@dataclass(frozen=True, slots=True)
class CandidateRider:
    """Snapshot of an online, verified rider eligible for dispatch."""

    rider_id: UUID | str
    current_point: GeoPoint
    active_load_units: int
    capacity_units: int
    recent_jobs_today: int
    speed_kmph: float = DEFAULT_SPEED_KMPH
    average_rating: float = 0.0
    available: bool = True
    active_stops: tuple[RouteStop, ...] = ()
    shift_end: datetime | None = None
    name: str = ""

    @property
    def has_capacity(self) -> bool:
        return self.active_load_units < self.capacity_units


@dataclass(frozen=True, slots=True)
class DeliveryQuoteRequest:
    vendor_point: GeoPoint
    dropoff_point: GeoPoint
    prep_minutes: int
    window_start: datetime
    window_end: datetime
    now: datetime
    parcel_units: int = 1
    prepay_cash_point: GeoPoint | None = None
    order_id: UUID | str = "quote"
    priority: int = 0
    pickup_window_end: datetime | None = None
    pickup_service_minutes: float = 0.0
    service_minutes: float = DEFAULT_SERVICE_MINUTES


@dataclass(frozen=True, slots=True)
class RiderAssignmentCandidate:
    rider_id: UUID | str
    incremental_seconds: int
    eta_dropoff: datetime
    recent_jobs_today: int
    is_good_match: bool = False
    vrptw_cost: float = 0.0
    wait_seconds: int = 0
    slack_seconds: int = 0
    total_distance_km: float = 0.0
    planned_stops: tuple[RouteStop, ...] = ()
    route_steps: tuple[PlannedRouteStep, ...] = ()


@dataclass(frozen=True, slots=True)
class DeliveryQuoteResult:
    feasible: bool
    recommended_rider: RiderAssignmentCandidate | None
    ranked_riders: list[RiderAssignmentCandidate]
    estimated_dropoff: datetime | None
    reason: str
    method: str = "vrptw_astar_delivery_optimizer"


@dataclass(frozen=True, slots=True)
class BatchRiderRoute:
    """Optimized multi-stop VRPTW + A* route plan for a single rider."""

    rider_id: UUID | str
    rider_name: str
    order_ids: tuple[UUID | str, ...]
    stops: tuple[RouteStop, ...]
    schedule: RouteSchedule
    route_steps: tuple[PlannedRouteStep, ...]


@dataclass(frozen=True, slots=True)
class BatchOptimizationResult:
    """Complete VRPTW batch optimization outcome across orders and riders."""

    routes: tuple[BatchRiderRoute, ...]
    unassigned_order_ids: tuple[UUID | str, ...]
    method: str = "vrptw_astar_delivery_optimizer"


# ---------------------------------------------------------------------------
# VRPTW core simulation, insertion, local search, and A* step expansion
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class _BatchOrderItem:
    order_id: UUID | str
    stops: tuple[RouteStop, ...]
    pickup: Point
    dropoff: Point
    priority: int
    promised_minutes: int
    earliest_ready: datetime
    latest_dropoff: datetime
    direct_km: float
    urgency_sec: float


@dataclass(frozen=True, slots=True)
class _InsertionCandidate:
    stops: tuple[RouteStop, ...]
    schedule: RouteSchedule
    delta_travel_seconds: int
    delta_wait_seconds: int
    vrptw_cost: float
    eta_dropoff: datetime
    dropoff_wait_seconds: int
    dropoff_slack_seconds: int


def _build_order_stops(
    *,
    order_id: UUID | str,
    vendor_point: GeoPoint,
    dropoff_point: GeoPoint,
    prep_ready_at: datetime,
    window_start: datetime,
    window_end: datetime,
    now: datetime,
    parcel_units: int,
    priority: int,
    prepay_cash_point: GeoPoint | None,
    pickup_window_end: datetime | None,
    pickup_service_seconds: int,
    dropoff_service_seconds: int,
) -> tuple[RouteStop, ...]:
    pickup_latest = pickup_window_end or window_end
    stops: list[RouteStop] = []
    if prepay_cash_point is not None:
        stops.append(
            RouteStop(
                order_id=order_id,
                action="cash_collect",
                point=prepay_cash_point,
                earliest=now,
                latest=pickup_latest,
                service_seconds=DEFAULT_PREPAY_SERVICE_SECONDS,
                load_delta=0,
                priority=priority,
            )
        )
    stops.append(
        RouteStop(
            order_id=order_id,
            action="pickup",
            point=vendor_point,
            earliest=prep_ready_at,
            latest=pickup_latest,
            service_seconds=pickup_service_seconds,
            load_delta=parcel_units,
            priority=priority,
        )
    )
    stops.append(
        RouteStop(
            order_id=order_id,
            action="dropoff",
            point=dropoff_point,
            earliest=window_start,
            latest=window_end,
            service_seconds=dropoff_service_seconds,
            load_delta=-parcel_units,
            priority=priority,
        )
    )
    return tuple(stops)


def _stops_from_quote_request(request: DeliveryQuoteRequest) -> tuple[RouteStop, ...]:
    return _build_order_stops(
        order_id=request.order_id,
        vendor_point=request.vendor_point,
        dropoff_point=request.dropoff_point,
        prep_ready_at=request.now + timedelta(minutes=max(request.prep_minutes, 0)),
        window_start=request.window_start,
        window_end=request.window_end,
        now=request.now,
        parcel_units=max(request.parcel_units, 1),
        priority=request.priority,
        prepay_cash_point=request.prepay_cash_point,
        pickup_window_end=request.pickup_window_end,
        pickup_service_seconds=int(round(max(request.pickup_service_minutes, 0.0) * 60)),
        dropoff_service_seconds=int(round(max(request.service_minutes, 0.0) * 60)),
    )


def _parse_datetime(raw: Any, reference_time: datetime) -> datetime | None:
    if isinstance(raw, datetime):
        return raw if raw.tzinfo is not None else raw.replace(tzinfo=reference_time.tzinfo or UTC)
    if isinstance(raw, str) and raw.strip():
        try:
            parsed = datetime.fromisoformat(raw.strip())
            return (
                parsed
                if parsed.tzinfo is not None
                else parsed.replace(tzinfo=reference_time.tzinfo or UTC)
            )
        except ValueError:
            return None
    return None


def _batch_item_from_order_dict(order: Order, reference_time: datetime) -> _BatchOrderItem:
    pickup_pt, dropoff_pt = order_points(order)
    vendor_geo = GeoPoint(pickup_pt[0], pickup_pt[1])
    dropoff_geo = GeoPoint(dropoff_pt[0], dropoff_pt[1])

    prep_minutes = max(_safe_int(order.get("prep_minutes"), 0), 0)
    ready_at = _parse_datetime(order.get("ready_at"), reference_time) or (
        reference_time + timedelta(minutes=prep_minutes)
    )

    promised = _safe_int(order.get("promised_minutes"), 0)
    win_start = _parse_datetime(order.get("window_start"), reference_time)
    if win_start is None:
        win_start_min = order.get("window_start_minutes")
        win_start = (
            reference_time + timedelta(minutes=_safe_float(win_start_min, 0.0))
            if win_start_min not in (None, "")
            else reference_time
        )

    win_end = _parse_datetime(order.get("window_end"), reference_time)
    if win_end is None:
        win_end_min = order.get("window_end_minutes")
        if win_end_min not in (None, ""):
            win_end = reference_time + timedelta(minutes=_safe_float(win_end_min, 0.0))
        elif promised > 0:
            win_end = reference_time + timedelta(minutes=promised)
        else:
            win_end = reference_time + timedelta(hours=_OPEN_HORIZON_HOURS)

    prepay_point: GeoPoint | None = None
    if order.get("prepay_lat") not in (None, "") and order.get("prepay_lng") not in (None, ""):
        prepay_point = GeoPoint(
            _safe_float(order.get("prepay_lat")),
            _safe_float(order.get("prepay_lng")),
        )

    order_id = order.get("id")
    priority = _safe_int(order.get("priority"), 0)
    parcel_units = max(_safe_int(order.get("parcel_units"), 1), 1)
    pickup_win_end = _parse_datetime(order.get("pickup_window_end"), reference_time)
    service_minutes = _safe_float(order.get("service_minutes"), DEFAULT_SERVICE_MINUTES)

    stops = _build_order_stops(
        order_id=order_id,
        vendor_point=vendor_geo,
        dropoff_point=dropoff_geo,
        prep_ready_at=ready_at,
        window_start=win_start,
        window_end=win_end,
        now=reference_time,
        parcel_units=parcel_units,
        priority=priority,
        prepay_cash_point=prepay_point,
        pickup_window_end=pickup_win_end,
        pickup_service_seconds=int(round(DEFAULT_PICKUP_SERVICE_MINUTES * 60)),
        dropoff_service_seconds=int(round(max(service_minutes, 0.0) * 60)),
    )
    return _BatchOrderItem(
        order_id=order_id,
        stops=stops,
        pickup=pickup_pt,
        dropoff=dropoff_pt,
        priority=priority,
        promised_minutes=promised,
        earliest_ready=ready_at,
        latest_dropoff=win_end,
        direct_km=haversine_km(pickup_pt, dropoff_pt),
        urgency_sec=_urgency_penalty_values(priority, promised) * 60.0,
    )


def _simulate_route(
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


def _ordered_insertions(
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
        yield from _ordered_insertions(updated, rest, idx + 1)


def _find_best_insertion(
    *,
    rider: CandidateRider,
    base_stops: tuple[RouteStop, ...],
    order_stops: tuple[RouteStop, ...],
    now: datetime,
    get_leg: LegFn,
    urgency_sec: float = 0.0,
    wait_weight: float = _DEFAULT_WAIT_WEIGHT,
    base_schedule: RouteSchedule | None = None,
) -> _InsertionCandidate | None:
    """Find minimum-cost VRPTW insertion of `order_stops` into `base_stops`."""
    if not rider.available:
        return None

    capacity = max(rider.capacity_units, 1)
    if base_schedule is None:
        base_schedule = _simulate_route(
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
    best: _InsertionCandidate | None = None
    best_key: tuple[float, int, int, datetime] | None = None

    for candidate_stops in _ordered_insertions(base_stops, order_stops):
        schedule = _simulate_route(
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
            best = _InsertionCandidate(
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


def _build_astar_route_steps(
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


def _route_objective(schedule: RouteSchedule, wait_weight: float = _DEFAULT_WAIT_WEIGHT) -> float:
    return schedule.total_travel_seconds + wait_weight * schedule.total_wait_seconds


def _remove_order_stops(
    stops: tuple[RouteStop, ...],
    order_id: UUID | str,
) -> tuple[RouteStop, ...]:
    return tuple(s for s in stops if s.order_id != order_id)


def _route_order_ids(stops: Sequence[RouteStop]) -> tuple[UUID | str, ...]:
    seen: list[UUID | str] = []
    for stop in stops:
        if stop.order_id not in seen:
            seen.append(stop.order_id)
    return tuple(seen)


def _solve_vrptw_batch(
    *,
    items: list[_BatchOrderItem],
    riders: list[CandidateRider],
    now: datetime,
    get_leg_for_rider: Callable[[CandidateRider], LegFn],
    traffic_multiplier: float,
    prefer_good_match: bool = True,
    max_improvement_iters: int = 25,
) -> tuple[
    dict[UUID | str, tuple[RouteStop, ...]],
    dict[UUID | str, RouteSchedule],
    list[_BatchOrderItem],
]:
    """Construct VRPTW routes and refine them with intra/inter-route relocate & rescue."""
    available_riders = [r for r in riders if r.available]
    if not available_riders:
        return {}, {}, list(items)

    items_by_id: dict[UUID | str, _BatchOrderItem] = {item.order_id: item for item in items}
    rider_by_id: dict[UUID | str, CandidateRider] = {r.rider_id: r for r in available_riders}
    leg_fns: dict[UUID | str, LegFn] = {r.rider_id: get_leg_for_rider(r) for r in available_riders}

    routes: dict[UUID | str, tuple[RouteStop, ...]] = {
        r.rider_id: tuple(r.active_stops) for r in available_riders
    }
    schedules: dict[UUID | str, RouteSchedule] = {}
    for r in available_riders:
        sched = _simulate_route(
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

    unassigned: list[_BatchOrderItem] = []

    def _try_insert_best(
        item: _BatchOrderItem,
        excluded_rider_id: UUID | str | None = None,
    ) -> tuple[UUID | str, _InsertionCandidate] | None:
        good_candidates: list[
            tuple[tuple[float, int, int, str], UUID | str, _InsertionCandidate]
        ] = []
        all_candidates: list[
            tuple[tuple[float, int, int, str], UUID | str, _InsertionCandidate]
        ] = []

        for r in available_riders:
            if r.rider_id == excluded_rider_id or r.rider_id not in schedules:
                continue
            ins = _find_best_insertion(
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
            good = _is_good_match_metrics(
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

    # Phase 1: Priority + time-window cheapest insertion construction
    for item in sorted_items:
        picked = _try_insert_best(item)
        if picked is None:
            unassigned.append(item)
            continue
        rid, ins = picked
        routes[rid] = ins.stops
        schedules[rid] = ins.schedule

    # Phase 2: Bounded VRPTW local search (intra-route & inter-route relocate)
    for _ in range(max_improvement_iters):
        improved = False

        # Intra-route relocate: try reinserting each order inside the same rider's route
        for rid, cur_stops in list(routes.items()):
            order_ids = _route_order_ids(cur_stops)
            if len(order_ids) < 2 or rid not in schedules:
                continue
            r = rider_by_id[rid]
            cur_obj = _route_objective(schedules[rid])
            for oid in order_ids:
                item = items_by_id.get(oid)
                if item is None:
                    continue
                reduced = _remove_order_stops(cur_stops, oid)
                reduced_sched = _simulate_route(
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
                ins = _find_best_insertion(
                    rider=r,
                    base_stops=reduced,
                    order_stops=item.stops,
                    now=now,
                    get_leg=leg_fns[rid],
                    urgency_sec=item.urgency_sec,
                    base_schedule=reduced_sched,
                )
                if ins is not None and _route_objective(ins.schedule) < cur_obj - 1e-6:
                    routes[rid] = ins.stops
                    schedules[rid] = ins.schedule
                    improved = True
                    break

        # Inter-route relocate: move an order to another rider if combined cost drops
        for src_rid, src_stops in list(routes.items()):
            if src_rid not in schedules:
                continue
            src_rider = rider_by_id[src_rid]
            for oid in _route_order_ids(src_stops):
                item = items_by_id.get(oid)
                if item is None:
                    continue
                reduced_src = _remove_order_stops(src_stops, oid)
                reduced_src_sched = _simulate_route(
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

                src_anchor = (
                    reduced_src[-1].point if reduced_src else src_rider.current_point
                )
                src_is_good = _is_good_match_metrics(
                    current=(src_anchor.lat, src_anchor.lng),
                    pickup=item.pickup,
                    dropoff=item.dropoff,
                    speed_kmph=src_rider.speed_kmph,
                    rating=src_rider.average_rating,
                    traffic_multiplier=traffic_multiplier,
                )

                src_delta = _route_objective(schedules[src_rid]) - _route_objective(
                    reduced_src_sched
                )
                best_dst: tuple[UUID | str, _InsertionCandidate, float] | None = None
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
                        dst_is_good = _is_good_match_metrics(
                            current=(dst_anchor.lat, dst_anchor.lng),
                            pickup=item.pickup,
                            dropoff=item.dropoff,
                            speed_kmph=dst_rider.speed_kmph,
                            rating=dst_rider.average_rating,
                            traffic_multiplier=traffic_multiplier,
                        )
                        if not dst_is_good:
                            continue
                    ins = _find_best_insertion(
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
                    dst_delta = _route_objective(ins.schedule) - _route_objective(
                        schedules[dst_rid]
                    )
                    net_change = dst_delta - src_delta
                    if net_change < -1e-6 and (best_dst is None or net_change < best_dst[2]):
                        best_dst = (dst_rid, ins, net_change)

                if best_dst is not None:
                    dst_rid, dst_ins, _ = best_dst
                    routes[src_rid] = reduced_src
                    schedules[src_rid] = reduced_src_sched
                    routes[dst_rid] = dst_ins.stops
                    schedules[dst_rid] = dst_ins.schedule
                    improved = True
                    break
            if improved:
                break

        if not improved:
            break

    # Phase 3: Unassigned rescue via 1-step relocate
    if unassigned:
        still_unassigned: list[_BatchOrderItem] = []
        for u_item in unassigned:
            rescued = False
            for src_rid, src_stops in list(routes.items()):
                if src_rid not in schedules or not src_stops:
                    continue
                src_rider = rider_by_id[src_rid]
                for oid in _route_order_ids(src_stops):
                    moved_item = items_by_id.get(oid)
                    if moved_item is None:
                        continue
                    reduced_src = _remove_order_stops(src_stops, oid)
                    reduced_src_sched = _simulate_route(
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
                    # Check if unassigned item now fits on src_rid AND moved_item fits elsewhere
                    fit_u = _find_best_insertion(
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
                    reloc = _try_insert_best(moved_item, excluded_rider_id=src_rid)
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
        unassigned = still_unassigned

    return routes, schedules, unassigned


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
