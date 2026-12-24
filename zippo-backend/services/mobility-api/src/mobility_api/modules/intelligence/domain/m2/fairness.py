"""Fairness layer helpers for M2: diversity, exposure balancing, and exploration."""

from __future__ import annotations

from mobility_api.modules.intelligence.domain.m2.models import M2Recommendation


def compute_exposure_boost(*, impression_count: int, max_impressions: int) -> float:
    """Bounded boost up to +0.15 for under-exposed items and vendors."""
    if max_impressions > 0:
        deficit_ratio = 1.0 - (impression_count / max_impressions)
    else:
        deficit_ratio = 0.5
    return round(0.15 * max(0.0, min(1.0, deficit_ratio)), 6)


def apply_diversity(scored: list[M2Recommendation], *, k: int) -> list[M2Recommendation]:
    """Ensure top k span >= 2 categories and >= 2 vendors when pool allows."""
    if len(scored) <= k:
        return list(scored)

    chosen: list[M2Recommendation] = [scored[0]]
    chosen_ids = {scored[0].candidate.product.id}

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
            accepted = (
                (pass_mode == "both" and new_vendor and new_cat)
                or (pass_mode == "vendor_or_cat" and (new_vendor or new_cat))
                or pass_mode == "any"
            )
            if accepted:
                chosen.append(item)
                chosen_ids.add(pid)
    return chosen


def inject_exploration_slot(
    *,
    selected: list[M2Recommendation],
    scored_pool: list[M2Recommendation],
) -> list[M2Recommendation]:
    """Replace the last selected slot with the lowest-impression remaining candidate."""
    selected_ids = {s.candidate.product.id for s in selected}
    remaining = [r for r in scored_pool if r.candidate.product.id not in selected_ids]
    if not remaining:
        return selected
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
