"""Bounded local synthetic grid A* pathfinder for M3 delivery routing."""

from __future__ import annotations

import math
from collections.abc import Sequence
from heapq import heappop, heappush

from mobility_api.modules.intelligence.domain.m3.routing.constants import (
    ASTAR_BASE_STEP_DEG,
    ASTAR_MAX_PATH_POINTS,
    ASTAR_PADDING_DEG,
    MAX_ASTAR_NODES,
)
from mobility_api.modules.intelligence.domain.m3.routing.geo import Point, clamp, haversine_km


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
    return clamp(row, 0, rows - 1), clamp(col, 0, cols - 1)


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
