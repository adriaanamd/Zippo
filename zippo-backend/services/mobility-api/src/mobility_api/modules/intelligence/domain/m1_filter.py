"""M1: Gift Intelligence Filter facade (PRD 7.4).

Delegates implementation to ``mobility_api.modules.intelligence.domain.m1``.
"""

from mobility_api.modules.intelligence.domain.m1 import (
    GiftFilterQuery,
    GiftIntelligenceFilter,
    M1Candidate,
    M1FilterResult,
    M1ScoreBreakdown,
    M1Weights,
)

__all__ = [
    "GiftFilterQuery",
    "GiftIntelligenceFilter",
    "M1Candidate",
    "M1FilterResult",
    "M1ScoreBreakdown",
    "M1Weights",
]
