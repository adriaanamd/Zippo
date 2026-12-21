"""SQLAlchemy ORM models and repository for gift requests and intelligence runs (FR-IS-01)."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import JSON, BigInteger, Boolean, DateTime, Float, ForeignKey, Integer, String, Uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from mobility_api.modules.intelligence.application.pipeline import LoggedRecommendationRun
from mobility_api.modules.intelligence.domain.m1_filter import GiftFilterQuery
from zippo_shared.domain.value_objects import uuid7
from zippo_shared.infrastructure.database import Base


class GiftRequestORM(Base):
    __tablename__ = "gift_requests"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    buyer_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    occasion: Mapped[str] = mapped_column(String(64), nullable=False)
    relationship: Mapped[str] = mapped_column(String(64), nullable=False)
    age_band: Mapped[str] = mapped_column(String(32), default="adult", nullable=False)
    budget_max_centavos: Mapped[int] = mapped_column(BigInteger, nullable=False)
    delivery_area: Mapped[str] = mapped_column(String(128), nullable=False)
    window_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    window_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    form_started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class RecommendationRunORM(Base):
    __tablename__ = "recommendation_runs"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    gift_request_id: Mapped[UUID] = mapped_column(
        ForeignKey("gift_requests.id", ondelete="CASCADE"), nullable=False
    )
    config_version: Mapped[str] = mapped_column(String(128), nullable=False)
    m1_candidate_count: Mapped[int] = mapped_column(Integer, nullable=False)
    relaxed_criteria: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    m1_latency_ms: Mapped[float] = mapped_column(Float, nullable=False)
    m2_latency_ms: Mapped[float] = mapped_column(Float, nullable=False)
    degraded_fallback: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class RecommendationItemORM(Base):
    __tablename__ = "recommendation_items"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    run_id: Mapped[UUID] = mapped_column(
        ForeignKey("recommendation_runs.id", ondelete="CASCADE"), nullable=False
    )
    product_id: Mapped[UUID] = mapped_column(ForeignKey("products.id"), nullable=False)
    vendor_id: Mapped[UUID] = mapped_column(ForeignKey("vendors.id"), nullable=False)
    rank: Mapped[int] = mapped_column(Integer, nullable=False)
    price_centavos: Mapped[int] = mapped_column(BigInteger, nullable=False)
    m1_score: Mapped[float] = mapped_column(Float, nullable=False)
    m2_score: Mapped[float] = mapped_column(Float, nullable=False)
    is_exploration: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    explanation: Mapped[str] = mapped_column(String(255), nullable=False)
    clicked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class SqlAlchemyRecommendationRunRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def save_gift_request_and_run(
        self,
        *,
        buyer_id: UUID | None,
        query: GiftFilterQuery,
        run: LoggedRecommendationRun,
    ) -> None:
        self._session.add(
            GiftRequestORM(
                id=run.gift_request_id,
                buyer_id=buyer_id,
                occasion=query.occasion,
                relationship=query.relationship,
                age_band=query.age_band,
                budget_max_centavos=query.budget_max.centavos,
                delivery_area=query.delivery_area,
                window_start=query.window_start,
                window_end=query.window_end,
                form_started_at=query.form_started_at,
                created_at=run.created_at,
            )
        )
        await self._session.flush()
        self._session.add(
            RecommendationRunORM(
                id=run.run_id,
                gift_request_id=run.gift_request_id,
                config_version=run.config_version,
                m1_candidate_count=run.m1_candidate_count,
                relaxed_criteria=run.relaxed_criteria,
                m1_latency_ms=run.m1_latency_ms,
                m2_latency_ms=run.m2_latency_ms,
                degraded_fallback=run.degraded_fallback,
                created_at=run.created_at,
            )
        )
        await self._session.flush()
        for item in run.items:
            self._session.add(
                RecommendationItemORM(
                    id=uuid7(),
                    run_id=run.run_id,
                    product_id=item.candidate.product.id,
                    vendor_id=item.candidate.vendor.id,
                    rank=item.rank,
                    price_centavos=item.candidate.product.price.centavos,
                    m1_score=item.candidate.score,
                    m2_score=item.m2_score,
                    is_exploration=item.is_exploration,
                    explanation=item.candidate.explanation,
                    clicked=False,
                )
            )
        await self._session.flush()

    async def mark_clicked(self, *, run_id: UUID, product_id: UUID) -> None:
        from sqlalchemy import update

        stmt = (
            update(RecommendationItemORM)
            .where(
                RecommendationItemORM.run_id == run_id,
                RecommendationItemORM.product_id == product_id,
            )
            .values(clicked=True)
        )
        await self._session.execute(stmt)

    async def list_recent_runs(self, *, limit: int = 100) -> list[dict[str, object]]:
        from sqlalchemy import select

        stmt = (
            select(RecommendationRunORM)
            .order_by(RecommendationRunORM.created_at.desc())
            .limit(limit)
        )
        rows = (await self._session.execute(stmt)).scalars().all()
        return [
            {
                "id": str(r.id),
                "config_version": r.config_version,
                "m1_candidate_count": r.m1_candidate_count,
                "m1_latency_ms": r.m1_latency_ms,
                "m2_latency_ms": r.m2_latency_ms,
                "degraded_fallback": r.degraded_fallback,
                "created_at": (
                    r.created_at if r.created_at.tzinfo else r.created_at.replace(tzinfo=UTC)
                ).isoformat(),
            }
            for r in rows
        ]
