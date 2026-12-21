"""Health and readiness endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Request
from pydantic import BaseModel
from sqlalchemy import text

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    status: str
    service: str
    database: str


@router.get("/health", response_model=HealthResponse)
async def health_check(request: Request) -> HealthResponse:
    """Liveness and database connectivity probe."""
    db_status = "not_configured"
    engine = getattr(request.app.state, "engine", None)
    if engine is not None:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        db_status = "ok"
    settings = getattr(request.app.state, "settings", None)
    service_name = getattr(settings, "service_name", "zippo-api") if settings else "zippo-api"
    return HealthResponse(status="ok", service=service_name, database=db_status)
