"""Vector similarity and preference encoding utilities for M2 (PRD 7.4)."""

from __future__ import annotations

import math

from mobility_api.modules.intelligence.domain.m1_filter import GiftFilterQuery
from mobility_api.modules.intelligence.domain.m2.models import HistoricalInteraction

OCCASIONS = [
    "birthday",
    "anniversary",
    "graduation",
    "congratulations",
    "thank_you",
    "just_because",
]
RECIPIENTS = ["partner", "close_friend", "parent", "sibling", "colleague", "teacher"]
CATEGORIES = ["flowers", "cakes", "chocolates", "gift_sets", "pastries"]
TIERS = ["budget", "standard", "premium"]
STYLES = ["warm", "sweet", "artisan", "classic"]


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """Compute cosine similarity in [0, 1] for non-negative feature vectors."""
    if len(a) != len(b) or not a:
        return 0.0
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def build_preference_vector(
    *,
    query: GiftFilterQuery,
    history: list[HistoricalInteraction],
    decay_half_life_days: float = 14.0,
) -> list[float]:
    """Build 24-dim preference vector dominated by the current request (PRD 7.4)."""
    occ_norm = query.occasion.strip().lower().replace(" ", "_")
    rec_norm = query.relationship.strip().lower().replace(" ", "_")
    tier_norm = (
        query.preferred_tier.value
        if query.preferred_tier
        else (
            "budget"
            if query.budget_max.centavos <= 35_000
            else "standard" if query.budget_max.centavos <= 75_000 else "premium"
        )
    )

    pref: list[float] = []
    pref.extend(1.5 if o == occ_norm else 0.0 for o in OCCASIONS)
    pref.extend(1.2 if r == rec_norm else 0.0 for r in RECIPIENTS)
    pref.extend(0.3 for _ in CATEGORIES)
    pref.extend(0.8 if t == tier_norm else 0.0 for t in TIERS)
    pref.extend(0.2 for _ in STYLES)

    # Blend decayed buyer history with smaller weight so current request remains strongest signal
    lam = math.log(2.0) / max(decay_half_life_days, 1.0)
    for item in history:
        if len(item.feature_vector) != len(pref):
            continue
        decay = math.exp(-lam * max(0.0, item.age_days)) * item.weight * 0.4
        for idx, val in enumerate(item.feature_vector):
            pref[idx] += val * decay
    return pref
