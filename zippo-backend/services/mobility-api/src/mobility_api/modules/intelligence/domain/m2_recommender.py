"""M2: Content-Based Recommendation Engine facade (PRD 7.4).

Delegates implementation to ``mobility_api.modules.intelligence.domain.m2``.
"""

from mobility_api.modules.intelligence.domain.m2 import (
    ContentRecommender,
    HistoricalInteraction,
    M2Recommendation,
    M2Result,
    build_preference_vector,
    cosine_similarity,
)

__all__ = [
    "ContentRecommender",
    "HistoricalInteraction",
    "M2Recommendation",
    "M2Result",
    "build_preference_vector",
    "cosine_similarity",
]
