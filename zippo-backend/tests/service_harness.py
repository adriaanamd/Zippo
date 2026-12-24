"""Test-only ASGI harness connecting core-api and mobility-api over in-process HTTP."""

from __future__ import annotations

from fastapi import FastAPI
from httpx import ASGITransport, AsyncBaseTransport

from core_api.main import create_core_app
from mobility_api.main import create_mobility_app
from zippo_shared.clients import CoreHttpClient, MobilityHttpClient
from zippo_shared.config import Settings


def create_microservice_test_gateway(settings: Settings) -> FastAPI:
    """Mount core-api and mobility-api behind a single test ASGI app with live HTTP clients.

    Not used in production — Docker Compose / Lightsail run each service in its own container
    behind Caddy.
    """
    core_holder: dict[str, FastAPI] = {}
    mobility_holder: dict[str, FastAPI] = {}

    class _LazyTransport(AsyncBaseTransport):
        def __init__(self, target_holder: dict[str, FastAPI]) -> None:
            self._holder = target_holder

        async def handle_async_request(self, request):
            transport = ASGITransport(app=self._holder["app"])
            return await transport.handle_async_request(request)

    mobility_client = MobilityHttpClient(
        base_url="http://mobility-api",
        service_key=settings.internal_service_key,
        transport=_LazyTransport(mobility_holder),  # type: ignore[arg-type]
    )
    core_client = CoreHttpClient(
        base_url="http://core-api",
        service_key=settings.internal_service_key,
        transport=_LazyTransport(core_holder),  # type: ignore[arg-type]
    )

    core_app = create_core_app(settings, mobility_client=mobility_client)
    mobility_app = create_mobility_app(settings, core_client=core_client)

    # Share the SQLite in-memory engine in tests so both services observe the same test DB.
    mobility_app.state.engine = core_app.state.engine
    mobility_app.state.session_factory = core_app.state.session_factory

    core_holder["app"] = core_app
    mobility_holder["app"] = mobility_app

    # Expose combined route table strictly for single-client pytest convenience.
    gateway = FastAPI(title="ZIPPO Test Gateway")
    gateway.state = core_app.state
    gateway.state.core_client = core_client
    gateway.state.mobility_client = mobility_client
    for attr in ("rider_provider_factory", "zone_checker_factory", "travel_times"):
        if hasattr(mobility_app.state, attr):
            setattr(gateway.state, attr, getattr(mobility_app.state, attr))
    gateway.user_middleware = list(core_app.user_middleware)
    gateway.exception_handlers = dict(core_app.exception_handlers)
    for route in [*core_app.routes, *mobility_app.routes]:
        if route not in gateway.routes:
            gateway.routes.append(route)
    gateway.middleware_stack = gateway.build_middleware_stack()
    return gateway
