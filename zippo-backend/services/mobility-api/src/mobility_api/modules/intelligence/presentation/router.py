"""FastAPI inbound HTTP adapter for /v1/gift-requests and /v1/delivery/quote (PRD 9.5)."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from mobility_api.core_adapter import (
    HttpProductRepository,
    HttpVendorRepository,
    get_core_client,
)
from mobility_api.modules.dispatch.infrastructure.repositories import (
    SqlAlchemyServiceZoneRepository,
)
from mobility_api.modules.intelligence.application.pipeline import (
    CandidateRiderProvider,
    IntelligencePipelineService,
    ZoneServiceabilityChecker,
)
from mobility_api.modules.intelligence.domain.m1_filter import M1Weights
from mobility_api.modules.intelligence.domain.m3_optimizer import (
    CandidateRider,
    RoadFactorTravelTimeAdapter,
)
from mobility_api.modules.intelligence.infrastructure.repositories import (
    SqlAlchemyRecommendationRunRepository,
)
from zippo_shared.auth import (
    AuthPrincipal,
    get_db_session,
    get_optional_principal,
)
from zippo_shared.domain.pricing import calculate_delivery_fee_centavos
from zippo_shared.domain.value_objects import GeoPoint
from zippo_shared.infrastructure.system_clock import SystemClock, Uuid7Generator

router = APIRouter(prefix="/v1", tags=["intelligence"])


class _DefaultRiderProvider:
    async def list_online_verified_riders(self) -> list[CandidateRider]:
        return []


class _DefaultZoneChecker:
    async def is_serviceable(self, area: str, point: GeoPoint | None = None) -> bool:
        return bool(area.strip())


async def get_intelligence_service(
    request: Request,
    session: AsyncSession = Depends(get_db_session),
) -> IntelligencePipelineService:
    core_client = get_core_client(request)
    config: dict[str, object] = {}
    try:
        cfg_resp = await core_client.get_active_config()
        raw_cfg = cfg_resp.get("config", {})
        if isinstance(raw_cfg, dict):
            config = raw_cfg
    except Exception:
        pass
    rider_provider: CandidateRiderProvider = getattr(
        request.app.state, "rider_provider_factory", lambda _s: _DefaultRiderProvider()
    )(session)
    zone_checker: ZoneServiceabilityChecker = getattr(
        request.app.state, "zone_checker_factory", lambda _s: _DefaultZoneChecker()
    )(session)
    travel_times = getattr(request.app.state, "travel_times", RoadFactorTravelTimeAdapter())
    return IntelligencePipelineService(
        products=HttpProductRepository(core_client),
        vendors=HttpVendorRepository(core_client),
        runs=SqlAlchemyRecommendationRunRepository(session),
        travel_times=travel_times,
        rider_provider=rider_provider,
        zone_checker=zone_checker,
        clock=SystemClock(),
        ids=Uuid7Generator(),
        epsilon=float(
            config.get(
                "m2_epsilon_pct",
                request.app.state.settings.m2_exploration_epsilon * 100,
            )
        )
        / 100,
    )


class GiftRequestPayload(BaseModel):
    occasion: str
    relationship: str
    age_band: str = "18-24"
    budget_max_centavos: int = Field(gt=0)
    delivery_area: str
    window_start: datetime
    window_end: datetime
    form_started_at: datetime | None = None


class RecommendedGiftDTO(BaseModel):
    rank: int
    product_id: UUID
    vendor_id: UUID
    shop_name: str
    name: str
    category_name: str
    price_centavos: int
    price_php: float
    lead_time_minutes: int
    explanation: str
    m1_score: float
    m2_score: float
    is_exploration: bool
    image_url: str | None = None


class GiftRequestResponse(BaseModel):
    run_id: UUID
    gift_request_id: UUID
    top_picks: list[RecommendedGiftDTO]
    all_matches_count: int
    relaxed_criteria: list[str]
    degraded_fallback: bool
    m1_latency_ms: float
    m2_latency_ms: float


class RecommendationClickRequest(BaseModel):
    run_id: UUID
    product_id: UUID


class DeliveryQuotePayload(BaseModel):
    vendor_lat: float
    vendor_lng: float
    dropoff_lat: float
    dropoff_lng: float
    prep_minutes: int = Field(ge=0)
    window_start: datetime
    window_end: datetime
    prepay_lat: float | None = None
    prepay_lng: float | None = None


class DeliveryQuoteResponse(BaseModel):
    feasible: bool
    recommended_rider_id: UUID | None
    estimated_dropoff: datetime | None
    feasible_rider_count: int
    reason: str
    delivery_fee_centavos: int
    service_fee_centavos: int


@router.post("/gift-requests", response_model=GiftRequestResponse)
async def create_gift_request(
    payload: GiftRequestPayload,
    request: Request,
    principal: AuthPrincipal | None = Depends(get_optional_principal),
    service: IntelligencePipelineService = Depends(get_intelligence_service),
) -> GiftRequestResponse:
    core_client = get_core_client(request)
    config_version = "m1-v1.0"
    config: dict[str, object] = {}
    flags: list[dict[str, object]] = []
    try:
        cfg_resp = await core_client.get_active_config()
        config_version = str(cfg_resp.get("version") or "m1-v1.0")
        raw_cfg = cfg_resp.get("config", {})
        if isinstance(raw_cfg, dict):
            config = raw_cfg
        flags = await core_client.list_feature_flags()
    except Exception:
        pass
    configured_weights = config.get("m1_weights", {})
    if not isinstance(configured_weights, dict):
        configured_weights = {}
    weights = M1Weights(
        version=config_version,
        w_occasion=float(configured_weights.get("w_occasion", 0.35)),
        w_recipient=float(configured_weights.get("w_recipient", 0.25)),
        w_tier=float(configured_weights.get("w_tier", 0.15)),
        w_local=float(configured_weights.get("w_local", 0.15)),
        w_freshness=float(configured_weights.get("w_freshness", 0.10)),
    )
    m2_flag = next((flag for flag in flags if flag.get("key") == "m2.content_recommender"), None)
    out = await service.recommend_gifts(
        buyer_id=principal.user_id if principal else None,
        occasion=payload.occasion,
        relationship=payload.relationship,
        age_band=payload.age_band,
        budget_max_centavos=payload.budget_max_centavos,
        delivery_area=payload.delivery_area,
        window_start=payload.window_start,
        window_end=payload.window_end,
        form_started_at=payload.form_started_at,
        weights=weights,
        m2_force_fail=m2_flag is not None and not bool(m2_flag.get("enabled", True)),
    )
    return GiftRequestResponse(
        run_id=out.run_id,
        gift_request_id=out.gift_request_id,
        top_picks=[
            RecommendedGiftDTO(
                rank=r.rank,
                product_id=r.candidate.product.id,
                vendor_id=r.candidate.vendor.id,
                shop_name=r.candidate.vendor.shop_name,
                name=r.candidate.product.name,
                category_name=r.candidate.product.category_name,
                price_centavos=r.candidate.product.price.centavos,
                price_php=r.candidate.product.price.pesos,
                lead_time_minutes=r.candidate.product.lead_time_minutes,
                explanation=r.candidate.explanation,
                m1_score=r.candidate.score,
                m2_score=r.m2_score,
                is_exploration=r.is_exploration,
                image_url=r.candidate.product.image_url,
            )
            for r in out.top_picks
        ],
        all_matches_count=len(out.all_matches),
        relaxed_criteria=out.relaxed_criteria,
        degraded_fallback=out.degraded_fallback,
        m1_latency_ms=out.m1_latency_ms,
        m2_latency_ms=out.m2_latency_ms,
    )


@router.post("/recommendations/click", status_code=204)
async def mark_recommendation_clicked(
    payload: RecommendationClickRequest,
    session: AsyncSession = Depends(get_db_session),
) -> None:
    await SqlAlchemyRecommendationRunRepository(session).mark_clicked(
        run_id=payload.run_id,
        product_id=payload.product_id,
    )


@router.post("/delivery/quote", response_model=DeliveryQuoteResponse)
async def quote_delivery(
    payload: DeliveryQuotePayload,
    request: Request,
    service: IntelligencePipelineService = Depends(get_intelligence_service),
    session: AsyncSession = Depends(get_db_session),
) -> DeliveryQuoteResponse:
    prepay = (
        GeoPoint(payload.prepay_lat, payload.prepay_lng)
        if payload.prepay_lat is not None and payload.prepay_lng is not None
        else None
    )
    res = await service.quote_delivery(
        vendor_point=GeoPoint(payload.vendor_lat, payload.vendor_lng),
        dropoff_point=GeoPoint(payload.dropoff_lat, payload.dropoff_lng),
        prep_minutes=payload.prep_minutes,
        window_start=payload.window_start,
        window_end=payload.window_end,
        prepay_cash_point=prepay,
    )
    config: dict[str, object] = {}
    try:
        cfg_resp = await get_core_client(request).get_active_config()
        raw_cfg = cfg_resp.get("config", {})
        if isinstance(raw_cfg, dict):
            config = raw_cfg
    except Exception:
        pass
    fee_rules = config.get("delivery_fee_rules", {})
    if not isinstance(fee_rules, dict):
        fee_rules = {}
    zones = await SqlAlchemyServiceZoneRepository(session).list_active()
    delivery_fee = calculate_delivery_fee_centavos(
        vendor_point=GeoPoint(payload.vendor_lat, payload.vendor_lng),
        dropoff_point=GeoPoint(payload.dropoff_lat, payload.dropoff_lng),
        window_start=payload.window_start,
        zones=zones,
        rules=fee_rules,
        default_base_fee_centavos=6000,
        timezone_name=request.app.state.settings.timezone,
        prepay_point=prepay,
    )
    return DeliveryQuoteResponse(
        feasible=res.feasible,
        recommended_rider_id=res.recommended_rider.rider_id if res.recommended_rider else None,
        estimated_dropoff=res.estimated_dropoff,
        feasible_rider_count=len(res.ranked_riders),
        reason=res.reason,
        delivery_fee_centavos=delivery_fee,
        service_fee_centavos=int(
            config.get(
                "service_fee_centavos",
                request.app.state.settings.default_service_fee_centavos,
            )
        ),
    )
