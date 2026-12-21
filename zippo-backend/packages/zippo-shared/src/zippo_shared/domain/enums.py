"""Cross-service domain enums shared across Core API, Mobility API, and Worker."""

from __future__ import annotations

from enum import StrEnum


class UserRole(StrEnum):
    """PRD 7.1 FR-AUTH-02 roles; one user may hold multiple roles."""

    BUYER = "buyer"
    VENDOR_OWNER = "vendor_owner"
    VENDOR_STAFF = "vendor_staff"
    RIDER = "rider"
    OPS_ADMIN = "ops_admin"
    SUPER_ADMIN = "super_admin"


class OrderStatus(StrEnum):
    """15-state order lifecycle shared between orders and dispatch services."""

    DRAFT = "draft"
    PENDING_CONFIRMATION = "pending_confirmation"
    AWAITING_VENDOR = "awaiting_vendor"
    ACCEPTED = "accepted"
    PREPARING = "preparing"
    READY = "ready"
    RIDER_ASSIGNED = "rider_assigned"
    PICKED_UP = "picked_up"
    DELIVERED = "delivered"
    CASH_COLLECTED = "cash_collected"
    CASH_REMITTED = "cash_remitted"
    CANCELLED = "cancelled"
    REFUSED_AT_DOOR = "refused_at_door"
    FAILED_DELIVERY = "failed_delivery"
    NEEDS_DISPATCH = "needs_dispatch"


class VendorApprovalStatus(StrEnum):
    PENDING_REVIEW = "pending_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    SUSPENDED = "suspended"


class ProductTier(StrEnum):
    BUDGET = "budget"
    STANDARD = "standard"
    PREMIUM = "premium"


class RiderVerificationStatus(StrEnum):
    PENDING_DOCS = "pending_docs"
    VERIFIED = "verified"
    SUSPENDED = "suspended"


class ShiftStatus(StrEnum):
    ONLINE = "online"
    ON_DELIVERY = "on_delivery"
    OFFLINE = "offline"


class OfferStatus(StrEnum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    DECLINED = "declined"
    EXPIRED = "expired"


class AssignmentStatus(StrEnum):
    ACTIVE = "active"
    COMPLETED = "completed"
    REASSIGNED = "reassigned"


class NotificationChannel(StrEnum):
    PUSH = "push"
    SMS = "sms"
    EMAIL = "email"
    OPS_CALL = "ops_call"


class NotificationStatus(StrEnum):
    QUEUED = "queued"
    DELIVERED = "delivered"
    RETRYING = "retrying"
    SUPPRESSED_OPT_OUT = "suppressed_opt_out"
