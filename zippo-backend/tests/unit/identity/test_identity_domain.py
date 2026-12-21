"""Unit tests for identity domain entities, Argon2id hashing, and JWT tokens."""

from datetime import UTC, datetime, timedelta

import pytest

from core_api.modules.identity.domain.models import Session, User, UserRole
from core_api.modules.identity.infrastructure.security import Argon2PasswordHasher, JwtTokenService
from zippo_shared.domain.exceptions import ForbiddenError, UnauthorizedError
from zippo_shared.domain.value_objects import uuid7


def test_user_requires_verified_phone_for_cod() -> None:
    user = User(id=uuid7(), email="mika@zippo.ph", password_hash="h", full_name="Mika Santos")
    with pytest.raises(ForbiddenError):
        user.require_verified_phone_for_cod()

    user.mark_phone_verified("+639171232048")
    user.require_verified_phone_for_cod()
    assert user.has_any_role(UserRole.BUYER)


def test_argon2_hash_and_jwt_roundtrip() -> None:
    hasher = Argon2PasswordHasher()
    digest = hasher.hash("secret-pass-123")
    assert digest.startswith("$argon2id$")
    assert hasher.verify("secret-pass-123", digest)
    assert not hasher.verify("wrong", digest)

    jwt_svc = JwtTokenService(secret_key="test-secret-key-32-bytes-minimum!!")
    user = User(
        id=uuid7(),
        email="jerome@zippo.ph",
        password_hash=digest,
        full_name="Jerome Cruz",
        roles={UserRole.BUYER, UserRole.OPS_ADMIN},
    )
    token = jwt_svc.create_access_token(user)
    claims = jwt_svc.decode_access_token(token)
    assert claims["sub"] == str(user.id)
    assert claims["roles"] == ["buyer", "ops_admin"]

    with pytest.raises(UnauthorizedError):
        jwt_svc.decode_access_token("invalid.token.here")


def test_session_revocation() -> None:
    now = datetime.now(UTC)
    sess = Session(
        id=uuid7(),
        user_id=uuid7(),
        refresh_token_hash="abc",
        device_label="mobile",
        expires_at=now + timedelta(days=7),
    )
    assert sess.is_valid(now)
    sess.revoke(now)
    assert not sess.is_valid(now + timedelta(seconds=1))
