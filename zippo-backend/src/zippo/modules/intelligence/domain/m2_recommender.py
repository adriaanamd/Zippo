"""M2: Content-Based Recommendation Engine with Fairness Layer (PRD 7.4).

- Cosine similarity between 24-dim item feature vector and request/decayed history vector.
- Cold-start safe: uses current request vector when buyer has no history.
- Excludes items recently purchased for the same recipient and out-of-stock items.
- Fairness layer:
  (a) Diversity constraint: top 3 span >= 2 categories and >= 2 vendors when candidates allow.
  (b) Exposure balancing: bounded boost for under-exposed vendors.
  (c) Exploration slot: with probability epsilon (default 10%), one slot uses low-impression item.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from uuid import UUID

from zippo.modules.intelligence.domain.m1_filter import GiftFilterQuery, M1Candidate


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
    occasions = [
        "birthday",
        "anniversary",
        "graduation",
        "congratulations",
        "thank_you",
        "just_because",
    ]
    recipients = ["partner", "close_friend", "parent", "sibling", "colleague", "teacher"]
    categories = ["flowers", "cakes", "chocolates", "gift_sets", "pastries"]
    tiers = ["budget", "standard", "premium"]
    styles = ["warm", "sweet", "artisan", "classic"]

    occ_norm = query.occasion.strip().lower().replace(" ", "_")
    rec_norm = query.relationship.strip().lower().replace(" ", "_")
    tier_norm = query.preferred_tier.value if query.preferred_tier else (
        "budget"
        if query.budget_max.centavos <= 35_000
        else "standard" if query.budget_max.centavos <= 75_000 else "premium"
    )

    pref: list[float] = []
    pref.extend(1.5 if o == occ_norm else 0.0 for o in occasions)
    pref.extend(1.2 if r == rec_norm else 0.0 for r in recipients)
    pref.extend(0.3 for _ in categories)
    pref.extend(0.8 if t == tier_norm else 0.0 for t in tiers)
    pref.extend(0.2 for _ in styles)

    # Blend decayed buyer history with smaller weight so current request remains strongest signal
    lam = math.log(2.0) / max(decay_half_life_days, 1.0)
    for item in history:
        if len(item.feature_vector) != len(pref):
            continue
        decay = math.exp(-lam * max(0.0, item.age_days)) * item.weight * 0.4
        for idx, val in enumerate(item.feature_vector):
            pref[idx] += val * decay
    return pref


class ContentRecommender:
    """Pure domain service implementing PRD 7.4 M2 content-based ranking + fairness."""

    def recommend(
        self,
        *,
        query: GiftFilterQuery,
        candidates: list[M1Candidate],
        history: list[HistoricalInteraction] | None = None,
        excluded_product_ids: set[UUID] | None = None,
        epsilon: float = 0.10,
        rng: random.Random | None = None,
    ) -> M2Result:
        excluded = excluded_product_ids or set()
        eligible = [
            c
            for c in candidates
            if c.product.id not in excluded and c.product.stock_qty > 0 and c.product.is_active
        ]
        if not eligible:
            return M2Result(top_picks=[], scored_pool=[])

        pref_vec = build_preference_vector(query=query, history=history or [])
        max_impressions = max((c.product.impression_count for c in eligible), default=0)

        scored: list[M2Recommendation] = []
        for cand in eligible:
            sim = cosine_similarity(cand.product.feature_vector(), pref_vec)
            # Exposure balancing: bounded boost up to +0.15 for under-exposed items/vendors
            if max_impressions > 0:
                deficit_ratio = 1.0 - (cand.product.impression_count / max_impressions)
            else:
                deficit_ratio = 0.5
            exposure_boost = round(0.15 * max(0.0, min(1.0, deficit_ratio)), 6)
            m2_score = round(0.65 * sim + 0.25 * cand.score + exposure_boost, 6)
            scored.append(
                M2Recommendation(
                    candidate=cand,
                    rank=0,
                    m2_score=m2_score,
                    cosine_similarity=round(sim, 6),
                    exposure_boost=exposure_boost,
                    is_exploration=False,
                )
            )

        scored.sort(
            key=lambda r: (-r.m2_score, r.candidate.product.price.centavos, str(r.candidate.product.id))
        )

        selected = self._apply_diversity(scored, k=3)
        prng = rng or random.Random()
        if len(selected) == 3 and len(scored) > 3 and prng.random() < epsilon:
            selected = self._inject_exploration_slot(selected=selected, scored_pool=scored)

        top_picks = [
            M2Recommendation(
                candidate=item.candidate,
                rank=idx + 1,
                m2_score=item.m2_score,
                cosine_similarity=item.cosine_similarity,
                exposure_boost=item.exposure_boost,
                is_exploration=item.is_exploration,
            )
            for idx, item in enumerate(selected)
        ]
        return M2Result(top_picks=top_picks, scored_pool=scored)

    @staticmethod
    def _apply_diversity(scored: list[M2Recommendation], *, k: int) -> list[M2Recommendation]:
        """Ensure top 3 span >= 2 categories and >= 2 vendors when pool allows."""
        if len(scored) <= k:
            return list(scored)

        chosen: list[M2Recommendation] = [scored[0]]
        chosen_ids = {scored[0].candidate.product.id}

        # Pick 2nd item preferring a different vendor and/or category when available
        for pass_mode in ("both", "vendor_or_cat", "any"):
            if len(chosen) >= k:
                break
            for item in scored[1:]:
                if len(chosen) >= k:
                    break
                pid = item.candidate.product.id
                if pid in chosen_ids:
                    continue
                vendors = {c.candidate.vendor.id for c in chosen}
                cats = {c.candidate.product.category_name for c in chosen}
                new_vendor = item.candidate.vendor.id not in vendors
                new_cat = item.candidate.product.category_name not in cats
                if pass_mode == "both" and new_vendor and new_cat:
                    chosen.append(item)
                    chosen_ids.add(pid)
                elif pass_mode == "vendor_or_cat" and (new_vendor or new_cat):
                    chosen.append(item)
                    chosen_ids.add(pid)
                elif pass_mode == "any":
                    chosen.append(item)
                    chosen_ids.add(pid)
        return chosen

    @staticmethod
    def _inject_exploration_slot(
        *,
        selected: list[M2Recommendation],
        scored_pool: list[M2Recommendation],
    ) -> list[M2Recommendation]:
        selected_ids = {s.candidate.product.id for s in selected}
        remaining = [r for r in scored_pool if r.candidate.product.id not in selected_ids]
        if not remaining:
            return selected
        # Lowest-impression item among remaining M1-approved candidates
        explorer = min(
            remaining,
            key=lambda r: (r.candidate.product.impression_count, -r.m2_score),
        )
        updated = list(selected)
        updated[-1] = M2Recommendation(
            candidate=explorer.candidate,
            rank=len(updated),
            m2_score=explorer.m2_score,
            cosine_similarity=explorer.cosine_similarity,
            exposure_boost=explorer.exposure_boost,
            is_exploration=True,
        )
        return updated
