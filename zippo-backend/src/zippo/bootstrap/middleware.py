"""HTTP middleware for request IDs and structured RED telemetry."""

from __future__ import annotations

import hmac
import logging
import time
from collections.abc import Awaitable, Callable

from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from zippo.shared.domain.value_objects import uuid7

logger = logging.getLogger("zippo.http")


class ApiKeyMiddleware(BaseHTTPMiddleware):
    """Require X-API-Key (or ?api_key= for SSE) on /v1/* routes when enabled."""

    def __init__(self, app: object, *, api_key: str, enabled: bool = True) -> None:
        super().__init__(app)  # type: ignore[arg-type]
        self._api_key = api_key
        self._enabled = enabled

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        if not self._enabled or not request.url.path.startswith("/v1"):
            return await call_next(request)
        if request.method == "OPTIONS":
            return await call_next(request)

        provided = request.headers.get("X-API-Key") or request.query_params.get("api_key") or ""
        if not provided or not hmac.compare_digest(provided, self._api_key):
            request_id = getattr(request.state, "request_id", None)
            return JSONResponse(
                status_code=401,
                content={
                    "error": {
                        "code": "invalid_api_key",
                        "message": "Missing or invalid X-API-Key",
                        "request_id": request_id,
                        "details": {},
                    }
                },
            )
        return await call_next(request)


class RequestContextMiddleware(BaseHTTPMiddleware):
    """Attach X-Request-ID and measure request duration (PRD 10 Observability)."""

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        request_id = request.headers.get("X-Request-ID") or str(uuid7())
        request.state.request_id = request_id
        start = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
        response.headers["X-Request-ID"] = request_id
        logger.info(
            "http_request method=%s path=%s status=%s latency_ms=%s request_id=%s",
            request.method,
            request.url.path,
            response.status_code,
            elapsed_ms,
            request_id,
        )
        return response
