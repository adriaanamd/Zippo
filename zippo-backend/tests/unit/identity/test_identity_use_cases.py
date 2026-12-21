"""Unit tests for IdentityService use cases using in-memory hexagonal ports."""

from datetime import UTC, datetime
from uuid import UUID

import pytest

from core_api.modules.identity.application.use_cases import IdentityService
from core_api.modules.identity.domain.models import Address, PhoneVerification, Session, User
from core_api.modules.identity.infrastructure.security import Argon2PasswordHasher, JwtTokenService
from zippo_shared.domain.exceptions import ConflictError, UnauthorizedError, ValidationError
from zippo_shared.infrastructure.in_memory_bus import InMemoryEventBus
from zippo_shared.infrastructure.system_clock import FixedClock, Uuid7Generator


class _InMemoryUserRepo:
    def __init__(self) -> None:
        self._by_id: dict[UUID, User] = {}
        self._by_email: dict[str, User] = {}

    async def get_by_id(self, user_id: UUID) -> User | None:
        return self._by_id.get(user_id)

    async def get_by_email(self, email: str) -> User | None:
        return self._by_email.get(email)

    async def save(self, user: User) -> None:
        self._by_id[user.id] = user
        self._by_email[user.email] = user


class _InMemorySessionRepo:
    def __init__(self) -> None:
        self._by_id: dict[UUID, Session] = {}

    async def get_by_token_hash(self, token_hash: str) -> Session | None:
        return next(
            (s for s in self._by_id.values() if s.refresh_token_hash == token_hash),
            None,
        )

    async def list_by_user(self, user_id: UUID) -> list[Session]:
        return [s for s in self._by_id.values() if s.user_id == user_id]

    async def get_by_id(self, session_id: UUID) -> Session | None:
        return self._by_id.get(session_id)

    async def save(self, session: Session) -> None:
        self._by_id[session.id] = session


class _InMemoryVerificationRepo:
    def __init__(self) -> None:
        self._latest: dict[UUID, PhoneVerification] = {}

    async def get_latest_for_user(self, user_id: UUID) -> PhoneVerification | None:
        return self._latest.get(user_id)

    async def save(self, verification: PhoneVerification) -> None:
        self._latest[verification.user_id] = verification


class _InMemoryAddressRepo:
    def __init__(self) -> None:
        self._items: dict[UUID, Address] = {}

    async def list_by_user(self, user_id: UUID) -> list[Address]:
        return [a for a in self._items.values() if a.user_id == user_id]

    async def get_by_id(self, address_id: UUID) -> Address | None:
        return self._items.get(address_id)

    async def save(self, address: Address) -> None:
        self._items[address.id] = address


class _SpySmsSender:
    def __init__(self) -> None:
        self.sent: list[tuple[str, str]] = []

    async def send_otp(self, phone: str, code: str) -> None:
        self.sent.append((phone, code))


def _make_service() -> tuple[IdentityService, FixedClock, _SpySmsSender, InMemoryEventBus]:
    clock = FixedClock(datetime(2026, 11, 28, 12, 0, tzinfo=UTC))
    sms = _SpySmsSender()
    bus = InMemoryEventBus()
    svc = IdentityService(
        users=_InMemoryUserRepo(),
        sessions=_InMemorySessionRepo(),
        verifications=_InMemoryVerificationRepo(),
        addresses=_InMemoryAddressRepo(),
        hasher=Argon2PasswordHasher(),
        tokens=JwtTokenService(secret_key="unit-test-secret-key-at-least-32-bytes"),
        sms_sender=sms,
        clock=clock,
        ids=Uuid7Generator(),
        events=bus,
    )
    return svc, clock, sms, bus


@pytest.mark.asyncio
async def test_register_login_refresh_rotation_and_otp() -> None:
    svc, clock, sms, bus = _make_service()
    tokens = await svc.register(
        email="Mika@Zippo.ph",
        password="StrongPassword1",
        full_name="Mika Santos",
    )
    assert tokens.user.email == "mika@zippo.ph"
    assert len(bus.published) == 1

    with pytest.raises(ConflictError):
        await svc.register(email="mika@zippo.ph", password="StrongPassword1", full_name="Dup")

    logged = await svc.login(email="mika@zippo.ph", password="StrongPassword1")
    rotated = await svc.refresh(refresh_token=logged.refresh_token)
    assert rotated.refresh_token != logged.refresh_token

    # Reusing the rotated token must fail
    with pytest.raises(UnauthorizedError):
        await svc.refresh(refresh_token=logged.refresh_token)

    code = await svc.request_phone_otp(user_id=tokens.user.id, phone="+639171232048")
    assert sms.sent == [("+639171232048", code)]

    with pytest.raises(ValidationError):
        await svc.verify_phone_otp(user_id=tokens.user.id, code="000000")

    verified_user = await svc.verify_phone_otp(user_id=tokens.user.id, code=code)
    assert verified_user.phone_verified is True

    addr = await svc.add_address(
        user_id=tokens.user.id,
        label="Home",
        barangay="East Bajac-Bajac",
        street_line="18 Rizal Ave",
        landmark="Near Barangay Hall",
        lat=14.835,
        lng=120.283,
    )
    assert addr.barangay == "East Bajac-Bajac"
    assert len(await svc.list_addresses(user_id=tokens.user.id)) == 1
