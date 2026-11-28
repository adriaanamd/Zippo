"""Identity domain entities, roles, and invariants (PRD 7.1)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from uuid import UUID

from zippo.shared.domain.exceptions import ForbiddenError, ValidationError
from zippo.shared.domain.value_objects import GeoPoint


class UserRole(StrEnum):
    """PRD 7.1 FR-AUTH-02 roles; one user may hold multiple roles."""

    BUYER = "buyer"
    VENDOR_OWNER = "vendor_owner"
    VENDOR_STAFF = "vendor_staff"
    RIDER = "rider"
    OPS_ADMIN = "ops_admin"
    SUPER_ADMIN = "super_admin"


@dataclass
class User:
    """User aggregate root."""

    id: UUID
    email: str
    password_hash: str
    full_name: str
    phone: str | None = None
    phone_verified: bool = False
    is_active: bool = True
    roles: set[UserRole] = field(default_factory=lambda: {UserRole.BUYER})
    created_at: datetime | None = None

    def grant_role(self, role: UserRole) -> None:
        self.roles.add(role)

    def has_any_role(self, *allowed: UserRole) -> bool:
        return bool(self.roles.intersection(allowed))

    def require_verified_phone_for_cod(self) -> None:
        """Enforce FR-AUTH-01 / FR-PAY-05: verified phone before first COD order."""
        if not self.is_active:
            raise ForbiddenError("Account is inactive")
        if not self.phone or not self.phone_verified:
            raise ForbiddenError("A verified phone number is required before placing a COD order")

    def mark_phone_verified(self, phone: str) -> None:
        if not phone.startswith("+63") and not phone.startswith("09"):
            raise ValidationError("Phone number must be a valid Philippine mobile number")
        self.phone = phone
        self.phone_verified = True


@dataclass
class Session:
    """Refresh-token backed device session (PRD FR-AUTH-03)."""

    id: UUID
    user_id: UUID
    refresh_token_hash: str
    device_label: str
    expires_at: datetime
    revoked_at: datetime | None = None
    created_at: datetime | None = None

    def is_valid(self, now: datetime) -> bool:
        return self.revoked_at is None and self.expires_at > now

    def revoke(self, now: datetime) -> None:
        self.revoked_at = now


@dataclass
class PhoneVerification:
    """Short-lived OTP challenge for mandatory buyer phone verification."""

    id: UUID
    user_id: UUID
    phone: str
    otp_hash: str
    expires_at: datetime
    verified_at: datetime | None = None

    def can_verify(self, now: datetime) -> bool:
        return self.verified_at is None and self.expires_at > now


@dataclass(frozen=True, slots=True)
class Address:
    """Buyer saved delivery address with mandatory pin-drop coordinates (PRD 9.6 / 15)."""

    id: UUID
    user_id: UUID
    label: str
    barangay: str
    street_line: str
    landmark: str
    point: GeoPoint
