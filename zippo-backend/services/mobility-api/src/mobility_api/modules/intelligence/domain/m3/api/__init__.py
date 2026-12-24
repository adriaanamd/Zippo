"""Public async service and dict-based compatibility APIs for M3."""

from mobility_api.modules.intelligence.domain.m3.api.compat import (
    assign_orders,
    assignment_dict_from_schedule,
    build_route_plan,
    candidate_from_rider_dict,
    find_unassigned_orders,
    optimize_delivery,
    sync_astar_leg_fn,
)
from mobility_api.modules.intelligence.domain.m3.api.service import DeliveryOptimizer

__all__ = [
    "DeliveryOptimizer",
    "assign_orders",
    "assignment_dict_from_schedule",
    "build_route_plan",
    "candidate_from_rider_dict",
    "find_unassigned_orders",
    "optimize_delivery",
    "sync_astar_leg_fn",
]
