"""Intelligence pipeline orchestrator (M1 -> M2 -> M3) and offline eval harness (PRD 7.4)."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Protocol
from uuid import UUID

from mobility_api.modules.intelligence.domain.m1_filter import (
    GiftFilterQuery,
    GiftIntelligenceFilter,
    M1Candidate,
    M1Weights,
)
from mobility_api.modules.intelligence.domain.m2_recommender import (
    ContentRecommender,
    HistoricalInteraction,
    M2Recommendation,
)
from mobility_api.modules.intelligence.domain.m3_optimizer import (
    CandidateRider,
    DeliveryOptimizer,
    DeliveryQuoteRequest,
    DeliveryQuoteResult,
    TravelTimeProvider,
)
from zippo_shared.application.ports import Clock, IdGenerator
from zippo_shared.domain.contracts import CatalogProductDTO, CatalogVendorDTO
from zippo_shared.domain.value_objects import GeoPoint, Money


class ProductRepository(Protocol):
    async def list_active(self) -> list[CatalogProductDTO]: ...

    async def list_active_within_budget(
        self, *, budget_max_centavos: int
    ) -> list[CatalogProductDTO]: ...

    async def increment_impressions(self, product_ids: list[UUID]) -> None: ...


class VendorRepository(Protocol):
    async def list_approved(self) -> list[CatalogVendorDTO]: ...

    async def list_all(self) -> list[CatalogVendorDTO]: ...


@dataclass(frozen=True, slots=True)
class LoggedRecommendationRun:
    run_id: UUID
    gift_request_id: UUID
    config_version: str
    m1_candidate_count: int
    relaxed_criteria: list[str]
    m1_latency_ms: float
    m2_latency_ms: float
    degraded_fallback: bool
    items: list[M2Recommendation]
    created_at: datetime


class RecommendationRunRepository(Protocol):
    async def save_gift_request_and_run(
        self,
        *,
        buyer_id: UUID | None,
        query: GiftFilterQuery,
        run: LoggedRecommendationRun,
    ) -> None: ...

    async def mark_clicked(self, *, run_id: UUID, product_id: UUID) -> None: ...

    async def list_recent_runs(self, *, limit: int = 100) -> list[dict[str, object]]: ...


class CandidateRiderProvider(Protocol):
    async def list_online_verified_riders(self) -> list[CandidateRider]: ...


class ZoneServiceabilityChecker(Protocol):
    async def is_serviceable(self, area: str, point: GeoPoint | None = None) -> bool: ...


@dataclass(frozen=True, slots=True)
class GiftPipelineOutput:
    run_id: UUID
    gift_request_id: UUID
    top_picks: list[M2Recommendation]
    all_matches: list[M1Candidate]
    relaxed_criteria: list[str]
    degraded_fallback: bool
    m1_latency_ms: float
    m2_latency_ms: float


@dataclass(frozen=True, slots=True)
class OfflineEvalMetrics:
    total_requests: int
    precision_at_3: float
    mean_vendor_diversity: float
    mean_category_diversity: float
    budget_violation_count: int = 0
    details: list[dict[str, object]] = field(default_factory=list)


class IntelligencePipelineService:
    """Orchestrates M1 filter, M2 recommender, M3 delivery quoting, and FR-IS-01 logging."""

    def __init__(
        self,
        *,
        products: ProductRepository,
        vendors: VendorRepository,
        runs: RecommendationRunRepository,
        travel_times: TravelTimeProvider,
        rider_provider: CandidateRiderProvider,
        zone_checker: ZoneServiceabilityChecker,
        clock: Clock,
        ids: IdGenerator,
        epsilon: float = 0.10,
    ) -> None:
        self._products = products
        self._vendors = vendors
        self._runs = runs
        self._m1 = GiftIntelligenceFilter()
        self._m2 = ContentRecommender()
        self._m3 = DeliveryOptimizer(travel_times)
        self._riders = rider_provider
        self._zones = zone_checker
        self._clock = clock
        self._ids = ids
        self._epsilon = epsilon

    async def recommend_gifts(
        self,
        *,
        buyer_id: UUID | None,
        occasion: str,
        relationship: str,
        age_band: str,
        budget_max_centavos: int,
        delivery_area: str,
        window_start: datetime,
        window_end: datetime,
        form_started_at: datetime | None = None,
        history: list[HistoricalInteraction] | None = None,
        excluded_product_ids: set[UUID] | None = None,
        weights: M1Weights | None = None,
        m2_force_fail: bool = False,
    ) -> GiftPipelineOutput:
        now = self._clock.now()
        serviceable = await self._zones.is_serviceable(delivery_area)
        query = GiftFilterQuery(
            occasion=occasion,
            relationship=relationship,
            age_band=age_band,
            budget_max=Money(centavos=budget_max_centavos),
            delivery_area=delivery_area,
            window_start=window_start,
            window_end=window_end,
            now=now,
            zone_serviceable=serviceable,
            form_started_at=form_started_at,
        )

        t1_start = time.perf_counter()
        active_products = await self._products.list_active_within_budget(
            budget_max_centavos=budget_max_centavos
        )
        vendors_list = await self._vendors.list_all()
        vendors_by_id = {v.id: v for v in vendors_list}
        m1_result = self._m1.filter_and_rank(
            query=query,
            products=active_products,
            vendors_by_id=vendors_by_id,
            weights=weights if weights is not None else M1Weights(),
        )
        m1_latency_ms = round((time.perf_counter() - t1_start) * 1000, 3)

        t2_start = time.perf_counter()
        degraded = False
        try:
            if m2_force_fail:
                raise RuntimeError("Simulated M2 failure for graceful degradation")
            m2_res = self._m2.recommend(
                query=query,
                candidates=m1_result.candidates,
                history=history,
                excluded_product_ids=excluded_product_ids,
                epsilon=self._epsilon,
            )
            top_picks = m2_res.top_picks
        except Exception:
            # FR-IS-02: if M2 fails, show M1's top 3 rather than failing
            degraded = True
            top_picks = [
                M2Recommendation(
                    candidate=cand,
                    rank=idx + 1,
                    m2_score=cand.score,
                    cosine_similarity=0.0,
                    exposure_boost=0.0,
                    is_exploration=False,
                )
                for idx, cand in enumerate(m1_result.candidates[:3])
            ]
        m2_latency_ms = round((time.perf_counter() - t2_start) * 1000, 3)

        gift_request_id = self._ids.next_id()
        run_id = self._ids.next_id()
        cfg_version = (weights.version if weights else "m1-v1.0") + "|m2-content-v1"
        logged_run = LoggedRecommendationRun(
            run_id=run_id,
            gift_request_id=gift_request_id,
            config_version=cfg_version,
            m1_candidate_count=len(m1_result.candidates),
            relaxed_criteria=m1_result.relaxed_criteria,
            m1_latency_ms=m1_latency_ms,
            m2_latency_ms=m2_latency_ms,
            degraded_fallback=degraded,
            items=top_picks,
            created_at=now,
        )
        await self._runs.save_gift_request_and_run(
            buyer_id=buyer_id,
            query=query,
            run=logged_run,
        )
        await self._products.increment_impressions([p.candidate.product.id for p in top_picks])

        return GiftPipelineOutput(
            run_id=run_id,
            gift_request_id=gift_request_id,
            top_picks=top_picks,
            all_matches=m1_result.candidates,
            relaxed_criteria=m1_result.relaxed_criteria,
            degraded_fallback=degraded,
            m1_latency_ms=m1_latency_ms,
            m2_latency_ms=m2_latency_ms,
        )

    async def quote_delivery(
        self,
        *,
        vendor_point: GeoPoint,
        dropoff_point: GeoPoint,
        prep_minutes: int,
        window_start: datetime,
        window_end: datetime,
        prepay_cash_point: GeoPoint | None = None,
    ) -> DeliveryQuoteResult:
        riders = await self._riders.list_online_verified_riders()
        return await self._m3.evaluate_window(
            request=DeliveryQuoteRequest(
                vendor_point=vendor_point,
                dropoff_point=dropoff_point,
                prep_minutes=prep_minutes,
                window_start=window_start,
                window_end=window_end,
                now=self._clock.now(),
                prepay_cash_point=prepay_cash_point,
            ),
            riders=riders,
        )

    async def run_offline_eval(
        self,
        *,
        replay_requests: list[tuple[GiftFilterQuery, set[UUID]]],
        weights: M1Weights | None = None,
    ) -> OfflineEvalMetrics:
        """Offline evaluation harness replaying requests against candidate weights (FR-IS-03)."""
        if not replay_requests:
            return OfflineEvalMetrics(0, 0.0, 0.0, 0.0, 0)

        vendors_by_id = {v.id: v for v in await self._vendors.list_all()}
        hits = 0
        vendor_divs: list[int] = []
        cat_divs: list[int] = []
        budget_violations = 0

        for query, expected_relevant_ids in replay_requests:
            pool = await self._products.list_active_within_budget(
                budget_max_centavos=query.budget_max.centavos
            )
            m1_res = self._m1.filter_and_rank(
                query=query,
                products=pool,
                vendors_by_id=vendors_by_id,
                weights=weights or M1Weights(),
            )
            m2_res = self._m2.recommend(
                query=query,
                candidates=m1_res.candidates,
                epsilon=0.0,
            )
            picked_ids = {r.candidate.product.id for r in m2_res.top_picks}
            for rec in m2_res.top_picks:
                if rec.candidate.product.price > query.budget_max:
                    budget_violations += 1
            if picked_ids.intersection(expected_relevant_ids):
                hits += 1
            vendor_divs.append(len({r.candidate.vendor.id for r in m2_res.top_picks}))
            cat_divs.append(len({r.candidate.product.category_name for r in m2_res.top_picks}))

        n = len(replay_requests)
        return OfflineEvalMetrics(
            total_requests=n,
            precision_at_3=round(hits / n, 4),
            mean_vendor_diversity=round(sum(vendor_divs) / n, 4),
            mean_category_diversity=round(sum(cat_divs) / n, 4),
            budget_violation_count=budget_violations,
        )
