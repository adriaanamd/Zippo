"""FastAPI inbound HTTP adapter for /v1/auth and /v1/me endpoints (PRD 7.1)."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Cookie, Depends, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core_api.modules.identity.application.use_cases import AuthTokens, IdentityService
from core_api.modules.identity.presentation.dependencies import get_identity_service
from zippo_shared.auth import (
    AuthPrincipal,
    get_current_principal,
    get_db_session,
)
from zippo_shared.domain.enums import UserRole
from zippo_shared.domain.exceptions import NotFoundError, UnauthorizedError
from zippo_shared.domain.value_objects import uuid7
from zippo_shared.infrastructure.messaging import ConsentORM

router = APIRouter(prefix="/v1", tags=["identity"])

REFRESH_COOKIE_NAME = "zippo_refresh_token"


class RegisterRequest(BaseModel):
    email: str
    password: str = Field(min_length=8)
    full_name: str = Field(min_length=1, max_length=255)
    device_label: str = "web"


class LoginRequest(BaseModel):
    email: str
    password: str
    device_label: str = "web"


class RefreshRequest(BaseModel):
    refresh_token: str | None = None
    device_label: str = "web"


class DemoLoginRequest(BaseModel):
    role: str = "buyer"


DEMO_EMAIL_BY_ROLE: dict[str, str] = {
    "buyer": "mika@zippo.local",
    "vendor": "vendor1@zippo.local",
    "rider": "rider1@zippo.local",
    "admin": "ops@zippo.local",
}


class UserResponse(BaseModel):
    id: UUID
    email: str
    full_name: str
    phone: str | None
    phone_verified: bool
    roles: list[str]


class AuthResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserResponse


class OtpRequestPayload(BaseModel):
    phone: str


class OtpVerifyPayload(BaseModel):
    code: str = Field(min_length=6, max_length=6)


class SessionResponse(BaseModel):
    id: UUID
    device_label: str
    expires_at: datetime
    revoked_at: datetime | None


class AddressCreatePayload(BaseModel):
    label: str
    barangay: str
    street_line: str
    landmark: str = ""
    lat: float
    lng: float


class AddressResponse(BaseModel):
    id: UUID
    label: str
    barangay: str
    street_line: str
    landmark: str
    lat: float
    lng: float


class UpdateProfilePayload(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=255)
    phone: str | None = None


class ConsentUpdatePayload(BaseModel):
    consents: dict[str, bool]


def _to_auth_response(tokens: AuthTokens, response: Response, *, secure: bool) -> AuthResponse:
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=tokens.refresh_token,
        httponly=True,
        secure=secure,
        samesite="lax",
    )
    return AuthResponse(
        access_token=tokens.access_token,
        refresh_token=tokens.refresh_token,
        user=UserResponse(
            id=tokens.user.id,
            email=tokens.user.email,
            full_name=tokens.user.full_name,
            phone=tokens.user.phone,
            phone_verified=tokens.user.phone_verified,
            roles=sorted(r.value for r in tokens.user.roles),
        ),
    )


@router.post("/auth/register", response_model=AuthResponse, status_code=201)
async def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    service: IdentityService = Depends(get_identity_service),
) -> AuthResponse:
    tokens = await service.register(
        email=payload.email,
        password=payload.password,
        full_name=payload.full_name,
        device_label=payload.device_label,
        roles={UserRole.BUYER},
    )
    return _to_auth_response(tokens, response, secure=request.app.state.settings.cookie_secure)


@router.post("/auth/register-rider", response_model=AuthResponse, status_code=201)
async def register_rider_account(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    service: IdentityService = Depends(get_identity_service),
) -> AuthResponse:
    tokens = await service.register(
        email=payload.email,
        password=payload.password,
        full_name=payload.full_name,
        device_label=payload.device_label,
        roles={UserRole.RIDER},
    )
    return _to_auth_response(tokens, response, secure=request.app.state.settings.cookie_secure)


@router.post("/auth/register-vendor", response_model=AuthResponse, status_code=201)
async def register_vendor_account(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    service: IdentityService = Depends(get_identity_service),
) -> AuthResponse:
    tokens = await service.register(
        email=payload.email,
        password=payload.password,
        full_name=payload.full_name,
        device_label=payload.device_label,
        roles={UserRole.VENDOR_OWNER},
    )
    return _to_auth_response(tokens, response, secure=request.app.state.settings.cookie_secure)


@router.post("/auth/login", response_model=AuthResponse)
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    service: IdentityService = Depends(get_identity_service),
) -> AuthResponse:
    tokens = await service.login(
        email=payload.email,
        password=payload.password,
        device_label=payload.device_label,
    )
    return _to_auth_response(tokens, response, secure=request.app.state.settings.cookie_secure)


@router.post("/auth/demo-login", response_model=AuthResponse)
async def demo_login(
    payload: DemoLoginRequest,
    request: Request,
    response: Response,
    service: IdentityService = Depends(get_identity_service),
) -> AuthResponse:
    """Development/staging demo sign-in into seeded accounts (disabled in production)."""
    settings = request.app.state.settings
    if settings.app_env == "production":
        raise NotFoundError("Demo login is disabled in production")
    email = DEMO_EMAIL_BY_ROLE.get(payload.role.lower())
    if not email:
        raise NotFoundError("Unknown demo role")
    user = await service._users.get_by_email(email)
    if user is None:
        raise NotFoundError("Demo account is not seeded yet")
    tokens = await service._issue_session(user, device_label="demo-web")
    return _to_auth_response(tokens, response, secure=settings.cookie_secure)


@router.post("/auth/refresh", response_model=AuthResponse)
async def refresh_session(
    request: Request,
    response: Response,
    payload: RefreshRequest | None = None,
    zippo_refresh_token: str | None = Cookie(default=None),
    service: IdentityService = Depends(get_identity_service),
) -> AuthResponse:
    raw_token = (payload.refresh_token if payload else None) or zippo_refresh_token
    if not raw_token:
        raise UnauthorizedError("Missing refresh token")
    tokens = await service.refresh(
        refresh_token=raw_token,
        device_label=payload.device_label if payload else "web",
    )
    return _to_auth_response(tokens, response, secure=request.app.state.settings.cookie_secure)


@router.get("/me", response_model=UserResponse)
async def get_me(
    principal: AuthPrincipal = Depends(get_current_principal),
    service: IdentityService = Depends(get_identity_service),
) -> UserResponse:
    user = await service._users.get_by_id(principal.user_id)
    if user is None:
        raise NotFoundError("User not found")
    return UserResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        phone=user.phone,
        phone_verified=user.phone_verified,
        roles=sorted(r.value for r in user.roles),
    )


@router.patch("/me", response_model=UserResponse)
async def update_me(
    payload: UpdateProfilePayload,
    principal: AuthPrincipal = Depends(get_current_principal),
    service: IdentityService = Depends(get_identity_service),
) -> UserResponse:
    user = await service._users.get_by_id(principal.user_id)
    if user is None:
        raise NotFoundError("User not found")
    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.phone is not None:
        cleaned = payload.phone.strip() or None
        if cleaned != user.phone:
            user.phone = cleaned
            user.phone_verified = False
    await service._users.save(user)
    return UserResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        phone=user.phone,
        phone_verified=user.phone_verified,
        roles=sorted(r.value for r in user.roles),
    )


@router.get("/me/consents")
async def get_my_consents(
    principal: AuthPrincipal = Depends(get_current_principal),
    session: AsyncSession = Depends(get_db_session),
) -> dict[str, dict[str, bool]]:
    stmt = (
        select(ConsentORM)
        .where(ConsentORM.user_id == principal.user_id)
        .order_by(ConsentORM.recorded_at.asc())
    )
    rows = (await session.execute(stmt)).scalars().all()
    consents: dict[str, bool] = {
        "order_updates": True,
        "delivery_reminders": True,
        "occasion_reminders": False,
    }
    for row in rows:
        consents[row.purpose] = row.granted
    return {"consents": consents}


@router.put("/me/consents")
async def update_my_consents(
    payload: ConsentUpdatePayload,
    principal: AuthPrincipal = Depends(get_current_principal),
    session: AsyncSession = Depends(get_db_session),
) -> dict[str, dict[str, bool]]:
    now = datetime.now(UTC)
    for purpose, granted in payload.consents.items():
        session.add(
            ConsentORM(
                id=uuid7(),
                user_id=principal.user_id,
                purpose=purpose.strip(),
                granted=granted,
                recorded_at=now,
            )
        )
    await session.flush()
    return await get_my_consents(principal=principal, session=session)


@router.get("/me/sessions", response_model=list[SessionResponse])
async def list_sessions(
    principal: AuthPrincipal = Depends(get_current_principal),
    service: IdentityService = Depends(get_identity_service),
) -> list[SessionResponse]:
    sessions = await service.list_sessions(user_id=principal.user_id)
    return [
        SessionResponse(
            id=s.id,
            device_label=s.device_label,
            expires_at=s.expires_at,
            revoked_at=s.revoked_at,
        )
        for s in sessions
    ]


@router.delete("/me/sessions/{session_id}", status_code=204)
async def revoke_session(
    session_id: UUID,
    principal: AuthPrincipal = Depends(get_current_principal),
    service: IdentityService = Depends(get_identity_service),
) -> None:
    await service.revoke_session(user_id=principal.user_id, session_id=session_id)


@router.post("/me/phone/otp", status_code=202)
async def request_otp(
    payload: OtpRequestPayload,
    principal: AuthPrincipal = Depends(get_current_principal),
    service: IdentityService = Depends(get_identity_service),
) -> dict[str, str]:
    await service.request_phone_otp(user_id=principal.user_id, phone=payload.phone)
    return {"status": "otp_sent"}


@router.post("/me/phone/verify", response_model=UserResponse)
async def verify_otp(
    payload: OtpVerifyPayload,
    principal: AuthPrincipal = Depends(get_current_principal),
    service: IdentityService = Depends(get_identity_service),
) -> UserResponse:
    user = await service.verify_phone_otp(user_id=principal.user_id, code=payload.code)
    return UserResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        phone=user.phone,
        phone_verified=user.phone_verified,
        roles=sorted(r.value for r in user.roles),
    )


@router.post("/me/addresses", response_model=AddressResponse, status_code=201)
async def add_address(
    payload: AddressCreatePayload,
    principal: AuthPrincipal = Depends(get_current_principal),
    service: IdentityService = Depends(get_identity_service),
) -> AddressResponse:
    address = await service.add_address(
        user_id=principal.user_id,
        label=payload.label,
        barangay=payload.barangay,
        street_line=payload.street_line,
        landmark=payload.landmark,
        lat=payload.lat,
        lng=payload.lng,
    )
    return AddressResponse(
        id=address.id,
        label=address.label,
        barangay=address.barangay,
        street_line=address.street_line,
        landmark=address.landmark,
        lat=address.point.lat,
        lng=address.point.lng,
    )


@router.get("/me/addresses", response_model=list[AddressResponse])
async def list_addresses(
    principal: AuthPrincipal = Depends(get_current_principal),
    service: IdentityService = Depends(get_identity_service),
) -> list[AddressResponse]:
    items = await service.list_addresses(user_id=principal.user_id)
    return [
        AddressResponse(
            id=a.id,
            label=a.label,
            barangay=a.barangay,
            street_line=a.street_line,
            landmark=a.landmark,
            lat=a.point.lat,
            lng=a.point.lng,
        )
        for a in items
    ]
