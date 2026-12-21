"""FastAPI dependency wiring for identity use cases (shared auth lives in zippo_shared.auth)."""

from __future__ import annotations

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from core_api.modules.identity.application.use_cases import IdentityService
from core_api.modules.identity.infrastructure.repositories import (
    LoggingSmsOtpAdapter,
    SqlAlchemyAddressRepository,
    SqlAlchemyPhoneVerificationRepository,
    SqlAlchemySessionRepository,
    SqlAlchemyUserRepository,
)
from core_api.modules.identity.infrastructure.security import Argon2PasswordHasher
from zippo_shared.auth import (
    AuthPrincipal,
    get_current_principal,
    get_db_session,
    get_event_bus,
    get_optional_principal,
    get_token_service,
    require_roles,
)
from zippo_shared.infrastructure.system_clock import SystemClock, Uuid7Generator

_DEFAULT_SMS_ADAPTER = LoggingSmsOtpAdapter()

__all__ = [
    "AuthPrincipal",
    "get_current_principal",
    "get_db_session",
    "get_event_bus",
    "get_identity_service",
    "get_optional_principal",
    "get_token_service",
    "require_roles",
]


def get_identity_service(
    request: Request,
    session: AsyncSession = Depends(get_db_session),
) -> IdentityService:
    settings = request.app.state.settings
    sms_adapter = getattr(request.app.state, "sms_adapter", _DEFAULT_SMS_ADAPTER)
    return IdentityService(
        users=SqlAlchemyUserRepository(session),
        sessions=SqlAlchemySessionRepository(session),
        verifications=SqlAlchemyPhoneVerificationRepository(session),
        addresses=SqlAlchemyAddressRepository(session),
        hasher=Argon2PasswordHasher(),
        tokens=get_token_service(request),
        sms_sender=sms_adapter,
        clock=SystemClock(),
        ids=Uuid7Generator(),
        events=get_event_bus(request),
        refresh_ttl_seconds=settings.refresh_token_ttl_seconds,
        otp_ttl_seconds=settings.otp_ttl_seconds,
    )
