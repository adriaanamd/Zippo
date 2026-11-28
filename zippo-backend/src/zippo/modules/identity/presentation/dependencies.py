"""FastAPI authentication, RBAC, and DB session dependencies with RLS context."""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass
from uuid import UUID

from fastapi import Depends, Header, Request
from sqlalchemy.ext.asyncio import AsyncSession

from zippo.modules.identity.application.use_cases import IdentityService
from zippo.modules.identity.domain.models import UserRole
from zippo.modules.identity.infrastructure.repositories import (
    LoggingSmsOtpAdapter,
    SqlAlchemyAddressRepository,
    SqlAlchemyPhoneVerificationRepository,
    SqlAlchemySessionRepository,
    SqlAlchemyUserRepository,
)
from zippo.modules.identity.infrastructure.security import (
    Argon2PasswordHasher,
    JwtTokenService,
    parse_user_id_claim,
)
from zippo.shared.domain.exceptions import ForbiddenError, UnauthorizedError
from zippo.shared.infrastructure.database import apply_rls_context
from zippo.shared.infrastructure.in_memory_bus import InMemoryEventBus
from zippo.shared.infrastructure.system_clock import SystemClock, Uuid7Generator

_DEFAULT_SMS_ADAPTER = LoggingSmsOtpAdapter()


@dataclass(frozen=True, slots=True)
class AuthPrincipal:
    """Authenticated caller identity extracted from verified JWT claims."""

    user_id: UUID
    email: str
    roles: set[UserRole]
    phone_verified: bool


def get_token_service(request: Request) -> JwtTokenService:
    settings = request.app.state.settings
    return JwtTokenService(
        secret_key=settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
        access_ttl_seconds=settings.access_token_ttl_seconds,
    )


def get_event_bus(request: Request) -> InMemoryEventBus:
    bus = getattr(request.app.state, "event_bus", None)
    if bus is None:
        bus = InMemoryEventBus()
        request.app.state.event_bus = bus
    return bus


def get_optional_principal(
    request: Request,
    authorization: str | None = Header(default=None),
) -> AuthPrincipal | None:
    if not authorization:
        return None
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise UnauthorizedError("Invalid authorization header format")
    claims = get_token_service(request).decode_access_token(token)
    raw_roles = claims.get("roles", [])
    roles = {UserRole(str(r)) for r in raw_roles} if isinstance(raw_roles, list) else set()
    return AuthPrincipal(
        user_id=parse_user_id_claim(claims),
        email=str(claims.get("email", "")),
        roles=roles,
        phone_verified=bool(claims.get("phone_verified", False)),
    )


def get_current_principal(
    principal: AuthPrincipal | None = Depends(get_optional_principal),
) -> AuthPrincipal:
    if principal is None:
        raise UnauthorizedError("Authentication required")
    return principal


def require_roles(*allowed: UserRole) -> Callable[[AuthPrincipal], AuthPrincipal]:
    """FastAPI dependency enforcing role membership (PRD 7.1 FR-AUTH-05)."""

    def _checker(principal: AuthPrincipal = Depends(get_current_principal)) -> AuthPrincipal:
        if not principal.roles.intersection(allowed):
            raise ForbiddenError("Insufficient role permissions")
        return principal

    return _checker


async def get_db_session(
    request: Request,
    principal: AuthPrincipal | None = Depends(get_optional_principal),
) -> AsyncIterator[AsyncSession]:
    """Provide a transactional AsyncSession with PostgreSQL RLS context applied."""
    session_factory = request.app.state.session_factory
    async with session_factory() as session:
        try:
            await apply_rls_context(
                session,
                user_id=principal.user_id if principal else None,
                roles=[r.value for r in principal.roles] if principal else [],
            )
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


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
