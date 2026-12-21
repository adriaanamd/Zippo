"""Authentication guard for internal service-to-service HTTP endpoints."""

from __future__ import annotations

import hmac

from fastapi import Header, Request

from zippo_shared.domain.exceptions import UnauthorizedError

INTERNAL_KEY_HEADER = "X-Internal-Service-Key"


def require_internal_service_key(
    request: Request,
    x_internal_service_key: str | None = Header(default=None, alias=INTERNAL_KEY_HEADER),
) -> None:
    """Verify the shared internal service key using constant-time comparison."""
    settings = request.app.state.settings
    if settings.app_env == "test" and not settings.require_api_key:
        return
    expected = settings.internal_service_key
    if not x_internal_service_key or not hmac.compare_digest(x_internal_service_key, expected):
        raise UnauthorizedError("Missing or invalid X-Internal-Service-Key")
