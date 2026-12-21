"""Argon2id password hasher and SHA-256 token hash adapter (PRD 7.1 FR-AUTH-01)."""

from __future__ import annotations

import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

import jwt
from argon2 import PasswordHasher as _Argon2Hasher
from argon2.exceptions import VerifyMismatchError

from core_api.modules.identity.domain.models import User
from zippo_shared.domain.exceptions import UnauthorizedError


class Argon2PasswordHasher:
    """Password and OTP hashing via Argon2id."""

    def __init__(self) -> None:
        self._hasher = _Argon2Hasher()

    def hash(self, raw: str) -> str:
        return self._hasher.hash(raw)

    def verify(self, raw: str, hashed: str) -> bool:
        try:
            return self._hasher.verify(hashed, raw)
        except VerifyMismatchError:
            return False


class JwtTokenService:
    """Short-lived JWT access tokens + rotating refresh token generation."""

    def __init__(
        self,
        *,
        secret_key: str,
        algorithm: str = "HS256",
        access_ttl_seconds: int = 900,
    ) -> None:
        self._secret_key = secret_key
        self._algorithm = algorithm
        self._access_ttl_seconds = access_ttl_seconds

    def create_access_token(self, user: User) -> str:
        now = datetime.now(UTC)
        payload: dict[str, Any] = {
            "sub": str(user.id),
            "email": user.email,
            "roles": sorted(r.value for r in user.roles),
            "phone_verified": user.phone_verified,
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(seconds=self._access_ttl_seconds)).timestamp()),
        }
        return jwt.encode(payload, self._secret_key, algorithm=self._algorithm)

    def decode_access_token(self, token: str) -> dict[str, object]:
        try:
            decoded: dict[str, object] = jwt.decode(
                token,
                self._secret_key,
                algorithms=[self._algorithm],
            )
            return decoded
        except jwt.PyJWTError as exc:
            raise UnauthorizedError("Invalid or expired access token") from exc

    def generate_refresh_token(self) -> str:
        return secrets.token_urlsafe(48)

    def hash_token(self, token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()


def parse_user_id_claim(claims: dict[str, object]) -> UUID:
    """Extract UUID subject from decoded JWT claims."""
    sub = claims.get("sub")
    if not isinstance(sub, str):
        raise UnauthorizedError("Missing token subject")
    return UUID(sub)
