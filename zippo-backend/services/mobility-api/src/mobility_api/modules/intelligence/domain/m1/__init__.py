"""M1 Gift Intelligence Filter subpackage (PRD 7.4)."""

from mobility_api.modules.intelligence.domain.m1.constraints import (
    apply_soft_relaxation,
    filter_hard_constraints,
    matches_occasion,
    matches_recipient,
    to_manila_window_start,
)
from mobility_api.modules.intelligence.domain.m1.filter import GiftIntelligenceFilter
from mobility_api.modules.intelligence.domain.m1.models import (
    GiftFilterQuery,
    M1Candidate,
    M1FilterResult,
    M1ScoreBreakdown,
    M1Weights,
)
from mobility_api.modules.intelligence.domain.m1.scoring import (
    build_explanation,
    compute_score_breakdown,
    infer_tier,
)

__all__ = [
    "GiftFilterQuery",
    "GiftIntelligenceFilter",
    "M1Candidate",
    "M1FilterResult",
    "M1ScoreBreakdown",
    "M1Weights",
    "apply_soft_relaxation",
    "build_explanation",
    "compute_score_breakdown",
    "filter_hard_constraints",
    "infer_tier",
    "matches_occasion",
    "matches_recipient",
    "to_manila_window_start",
]
