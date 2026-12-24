"""ContentRecommender domain service implementing PRD 7.4 M2."""

from __future__ import annotations

import random
from uuid import UUID

from mobility_api.modules.intelligence.domain.m1_filter import GiftFilterQuery, M1Candidate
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
from mobility_api.modules.intelligence.domain.m2.vectors import (
    build_preference_vector,
    cosine_similarity,
)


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
            exposure_boost = compute_exposure_boost(
                impression_count=cand.product.impression_count,
                max_impressions=max_impressions,
            )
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
            key=lambda r: (
                -r.m2_score,
                r.candidate.product.price.centavos,
                str(r.candidate.product.id),
            )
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
        return apply_diversity(scored, k=k)

    @staticmethod
    def _inject_exploration_slot(
        *,
        selected: list[M2Recommendation],
        scored_pool: list[M2Recommendation],
    ) -> list[M2Recommendation]:
        return inject_exploration_slot(selected=selected, scored_pool=scored_pool)
