"""Stateless JWT verification and token generation shared across services."""

from __future__ import annotations

import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any, Protocol
from uuid import UUID

import jwt

from zippo_shared.domain.enums import UserRole
from zippo_shared.domain.exceptions import UnauthorizedError


class _TokenUserLike(Protocol):
    id: UUID
    email: str
    roles: set[UserRole]
    phone_verified: bool


class JwtTokenService:
    """Short-lived JWT access tokens + rotating refresh token helpers."""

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

    def create_access_token(self, user: _TokenUserLike) -> str:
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
