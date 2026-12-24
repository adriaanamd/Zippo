"""Domain models and result DTOs for M2 Content-Based Recommender (PRD 7.4)."""

from __future__ import annotations

from dataclasses import dataclass, field

from mobility_api.modules.intelligence.domain.m1_filter import M1Candidate


@dataclass(frozen=True, slots=True)
class HistoricalInteraction:
    """Buyer past order or click used with exponential time decay."""

    feature_vector: list[float]
    age_days: float
    weight: float = 1.0


@dataclass(frozen=True, slots=True)
class M2Recommendation:
    candidate: M1Candidate
    rank: int
    m2_score: float
    cosine_similarity: float
    exposure_boost: float
    is_exploration: bool


@dataclass(frozen=True, slots=True)
class M2Result:
    top_picks: list[M2Recommendation]
    scored_pool: list[M2Recommendation] = field(default_factory=list)
