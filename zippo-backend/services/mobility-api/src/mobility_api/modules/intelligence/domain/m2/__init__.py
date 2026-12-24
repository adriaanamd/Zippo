"""M2 Content-Based Recommendation Engine subpackage (PRD 7.4)."""

from mobility_api.modules.intelligence.domain.m2.fairness import (
    apply_diversity,
    compute_exposure_boost,
    inject_exploration_slot,
)
from mobility_api.modules.intelligence.domain.m2.models import (
    HistoricalInteraction,
    M2Recommendation,
    M2Result,
)
from mobility_api.modules.intelligence.domain.m2.recommender import ContentRecommender
from mobility_api.modules.intelligence.domain.m2.vectors import (
    build_preference_vector,
    cosine_similarity,
)

__all__ = [
    "ContentRecommender",
    "HistoricalInteraction",
    "M2Recommendation",
    "M2Result",
    "apply_diversity",
    "build_preference_vector",
    "compute_exposure_boost",
    "cosine_similarity",
    "inject_exploration_slot",
]
