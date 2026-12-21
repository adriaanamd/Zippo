"""Identity application use cases (register, login, refresh rotation, OTP, sessions, addresses)."""

from __future__ import annotations

import secrets
from dataclasses import dataclass
from datetime import timedelta
from typing import Protocol
from uuid import UUID

from core_api.modules.identity.domain.models import (
    Address,
    PhoneVerification,
    Session,
    User,
    UserRole,
)
from core_api.modules.identity.domain.ports import (
    AddressRepository,
    PasswordHasher,
    PhoneVerificationRepository,
    SessionRepository,
    TokenService,
    UserRepository,
)
from zippo_shared.application.events import DomainEvent
from zippo_shared.application.ports import Clock, EventPublisher, IdGenerator
from zippo_shared.domain.exceptions import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    UnauthorizedError,
    ValidationError,
)
from zippo_shared.domain.value_objects import GeoPoint


class SmsOtpSender(Protocol):
    """Outbound port for delivering SMS OTP codes."""

    async def send_otp(self, phone: str, code: str) -> None: ...


@dataclass(frozen=True, slots=True)
class AuthTokens:
    access_token: str
    refresh_token: str
    user: User


class IdentityService:
    """Application service orchestrating authentication, sessions, OTP, and addresses."""

    def __init__(
        self,
        *,
        users: UserRepository,
        sessions: SessionRepository,
        verifications: PhoneVerificationRepository,
        addresses: AddressRepository,
        hasher: PasswordHasher,
        tokens: TokenService,
        sms_sender: SmsOtpSender,
        clock: Clock,
        ids: IdGenerator,
        events: EventPublisher,
        refresh_ttl_seconds: int = 60 * 60 * 24 * 14,
        otp_ttl_seconds: int = 300,
    ) -> None:
        self._users = users
        self._sessions = sessions
        self._verifications = verifications
        self._addresses = addresses
        self._hasher = hasher
        self._tokens = tokens
        self._sms_sender = sms_sender
        self._clock = clock
        self._ids = ids
        self._events = events
        self._refresh_ttl = refresh_ttl_seconds
        self._otp_ttl = otp_ttl_seconds

    async def register(
        self,
        *,
        email: str,
        password: str,
        full_name: str,
        device_label: str = "web",
        roles: set[UserRole] | None = None,
    ) -> AuthTokens:
        normalized_email = email.strip().lower()
        if len(password) < 8:
            raise ValidationError("Password must be at least 8 characters")
        if await self._users.get_by_email(normalized_email) is not None:
            raise ConflictError("An account with this email already exists")

        now = self._clock.now()
        user = User(
            id=self._ids.next_id(),
            email=normalized_email,
            password_hash=self._hasher.hash(password),
            full_name=full_name.strip(),
            roles=roles or {UserRole.BUYER},
            created_at=now,
        )
        await self._users.save(user)
        tokens = await self._issue_session(user, device_label=device_label)
        await self._events.publish(
            DomainEvent(
                event_type="identity.user_registered",
                aggregate_id=user.id,
                payload={"email": user.email, "roles": [r.value for r in user.roles]},
            )
        )
        return tokens

    async def login(
        self,
        *,
        email: str,
        password: str,
        device_label: str = "web",
    ) -> AuthTokens:
        user = await self._users.get_by_email(email.strip().lower())
        if user is None or not self._hasher.verify(password, user.password_hash):
            raise UnauthorizedError("Invalid email or password")
        if not user.is_active:
            raise ForbiddenError("Account is disabled")
        return await self._issue_session(user, device_label=device_label)

    async def refresh(self, *, refresh_token: str, device_label: str = "web") -> AuthTokens:
        """Rotate refresh token and revoke old session (FR-AUTH-03)."""
        now = self._clock.now()
        token_hash = self._tokens.hash_token(refresh_token)
        session = await self._sessions.get_by_token_hash(token_hash)
        if session is None or not session.is_valid(now):
            raise UnauthorizedError("Invalid or expired refresh token")

        session.revoke(now)
        await self._sessions.save(session)

        user = await self._users.get_by_id(session.user_id)
        if user is None or not user.is_active:
            raise UnauthorizedError("User account is unavailable")
        return await self._issue_session(user, device_label=device_label or session.device_label)

    async def list_sessions(self, *, user_id: UUID) -> list[Session]:
        return await self._sessions.list_by_user(user_id)

    async def revoke_session(self, *, user_id: UUID, session_id: UUID) -> None:
        session = await self._sessions.get_by_id(session_id)
        if session is None or session.user_id != user_id:
            raise NotFoundError("Session not found")
        session.revoke(self._clock.now())
        await self._sessions.save(session)

    async def request_phone_otp(self, *, user_id: UUID, phone: str) -> str:
        user = await self._users.get_by_id(user_id)
        if user is None:
            raise NotFoundError("User not found")
        if not (phone.startswith("+63") or phone.startswith("09")):
            raise ValidationError("Phone must be a valid Philippine mobile number")
        code = f"{secrets.randbelow(1_000_000):06d}"
        verification = PhoneVerification(
            id=self._ids.next_id(),
            user_id=user.id,
            phone=phone,
            otp_hash=self._hasher.hash(code),
            expires_at=self._clock.now() + timedelta(seconds=self._otp_ttl),
        )
        await self._verifications.save(verification)
        await self._sms_sender.send_otp(phone, code)
        return code

    async def verify_phone_otp(self, *, user_id: UUID, code: str) -> User:
        now = self._clock.now()
        user = await self._users.get_by_id(user_id)
        if user is None:
            raise NotFoundError("User not found")
        verification = await self._verifications.get_latest_for_user(user_id)
        if verification is None or not verification.can_verify(now):
            raise ValidationError("No active OTP challenge found or OTP expired")
        if not self._hasher.verify(code, verification.otp_hash):
            raise ValidationError("Incorrect OTP code")

        verification.verified_at = now
        await self._verifications.save(verification)
        user.mark_phone_verified(verification.phone)
        await self._users.save(user)
        await self._events.publish(
            DomainEvent(
                event_type="identity.phone_verified",
                aggregate_id=user.id,
                payload={"phone": user.phone},
            )
        )
        return user

    async def add_address(
        self,
        *,
        user_id: UUID,
        label: str,
        barangay: str,
        street_line: str,
        landmark: str,
        lat: float,
        lng: float,
    ) -> Address:
        address = Address(
            id=self._ids.next_id(),
            user_id=user_id,
            label=label.strip(),
            barangay=barangay.strip(),
            street_line=street_line.strip(),
            landmark=landmark.strip(),
            point=GeoPoint(lat=lat, lng=lng),
        )
        await self._addresses.save(address)
        return address

    async def list_addresses(self, *, user_id: UUID) -> list[Address]:
        return await self._addresses.list_by_user(user_id)

    async def _issue_session(self, user: User, *, device_label: str) -> AuthTokens:
        now = self._clock.now()
        raw_refresh = self._tokens.generate_refresh_token()
        session = Session(
            id=self._ids.next_id(),
            user_id=user.id,
            refresh_token_hash=self._tokens.hash_token(raw_refresh),
            device_label=device_label,
            expires_at=now + timedelta(seconds=self._refresh_ttl),
            created_at=now,
        )
        await self._sessions.save(session)
        access_token = self._tokens.create_access_token(user)
        return AuthTokens(access_token=access_token, refresh_token=raw_refresh, user=user)
