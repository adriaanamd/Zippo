"""Identity outbound hexagonal ports."""

from __future__ import annotations

from typing import Protocol
from uuid import UUID

from core_api.modules.identity.domain.models import (
    Address,
    PhoneVerification,
    Session,
    User,
)


class PasswordHasher(Protocol):
    """Port for password & OTP hashing (Argon2id in production)."""

    def hash(self, raw: str) -> str: ...

    def verify(self, raw: str, hashed: str) -> bool: ...


class TokenService(Protocol):
    """Port for issuing and verifying JWT access tokens and opaque refresh tokens."""

    def create_access_token(self, user: User) -> str: ...

    def decode_access_token(self, token: str) -> dict[str, object]: ...

    def generate_refresh_token(self) -> str: ...

    def hash_token(self, token: str) -> str: ...


class UserRepository(Protocol):
    async def get_by_id(self, user_id: UUID) -> User | None: ...

    async def get_by_email(self, email: str) -> User | None: ...

    async def save(self, user: User) -> None: ...


class SessionRepository(Protocol):
    async def get_by_token_hash(self, token_hash: str) -> Session | None: ...

    async def list_by_user(self, user_id: UUID) -> list[Session]: ...

    async def get_by_id(self, session_id: UUID) -> Session | None: ...

    async def save(self, session: Session) -> None: ...


class PhoneVerificationRepository(Protocol):
    async def get_latest_for_user(self, user_id: UUID) -> PhoneVerification | None: ...

    async def save(self, verification: PhoneVerification) -> None: ...


class AddressRepository(Protocol):
    async def list_by_user(self, user_id: UUID) -> list[Address]: ...

    async def get_by_id(self, address_id: UUID) -> Address | None: ...

    async def save(self, address: Address) -> None: ...
