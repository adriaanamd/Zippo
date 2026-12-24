"""Bounded local synthetic grid A* pathfinder for M3 delivery routing."""

from __future__ import annotations

import math

from mobility_api.modules.intelligence.domain.m3.routing.constants import (
    ASTAR_BASE_STEP_DEG,
    ASTAR_MAX_PATH_POINTS,
    ASTAR_PADDING_DEG,
    MAX_ASTAR_NODES,
)
from mobility_api.modules.intelligence.domain.m3.routing.geo import Point, clamp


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
