"""Shared JWT verification, RBAC, and DB session context dependencies."""

from __future__ import annotations

from zippo_shared.auth.dependencies import (
    AuthPrincipal,
    get_current_principal,
    get_db_session,
    get_event_bus,
    get_optional_principal,
    get_token_service,
    require_roles,
)
from zippo_shared.auth.jwt import JwtTokenService, parse_user_id_claim

__all__ = [
    "AuthPrincipal",
    "JwtTokenService",
    "get_current_principal",
    "get_db_session",
    "get_event_bus",
    "get_optional_principal",
    "get_token_service",
    "parse_user_id_claim",
    "require_roles",
]
