"""FastAPI application factory."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from zippo_shared.bootstrap.errors import register_exception_handlers
from zippo_shared.bootstrap.health import router as health_router
from zippo_shared.bootstrap.middleware import ApiKeyMiddleware, RequestContextMiddleware
from zippo_shared.config import Settings, get_settings
from zippo_shared.infrastructure.database import build_engine, build_session_factory


def create_app(
    settings: Settings | None = None,
    *,
    routers: list[object] | None = None,
    enforce_api_key: bool | None = None,
) -> FastAPI:
    """Construct the FastAPI modular monolith app."""
    cfg = settings or get_settings()
    engine = build_engine(
        cfg.database_url,
        echo=cfg.database_echo,
        search_path=cfg.db_search_path,
    )
    session_factory = build_session_factory(engine)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        yield
        await engine.dispose()

    app = FastAPI(
        title=cfg.app_name,
        version="1.0.0",
        docs_url="/docs" if cfg.app_env != "production" else None,
        redoc_url="/redoc" if cfg.app_env != "production" else None,
        openapi_url="/openapi.json" if cfg.app_env != "production" else None,
        lifespan=lifespan,
    )
    app.state.settings = cfg
    app.state.engine = engine
    app.state.session_factory = session_factory

    api_key_enabled = (
        enforce_api_key
        if enforce_api_key is not None
        else (cfg.require_api_key and cfg.app_env != "test")
    )
    app.add_middleware(
        ApiKeyMiddleware,
        api_key=cfg.api_key,
        enabled=api_key_enabled,
    )
    app.add_middleware(RequestContextMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    register_exception_handlers(app)
    app.include_router(health_router)

    if routers:
        for router in routers:
            app.include_router(router)  # type: ignore[arg-type]

    return app
