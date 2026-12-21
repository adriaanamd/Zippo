"""Shared domain exception hierarchy mapped cleanly at the HTTP boundary."""

from __future__ import annotations

from typing import Any


class DomainError(Exception):
    """Base class for all business-rule and invariant violations."""

    code: str = "domain_error"
    status_code: int = 400

    def __init__(self, message: str, *, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}


class NotFoundError(DomainError):
    code = "not_found"
    status_code = 404


class ConflictError(DomainError):
    code = "conflict"
    status_code = 409


class UnauthorizedError(DomainError):
    code = "unauthorized"
    status_code = 401


class ForbiddenError(DomainError):
    code = "forbidden"
    status_code = 403


class ValidationError(DomainError):
    code = "validation_error"
    status_code = 422


class BudgetViolationError(DomainError):
    """Raised if a product exceeding stated budget ever reaches recommendation or order."""

    code = "budget_violation"
    status_code = 422


class InvalidStateTransitionError(DomainError):
    code = "invalid_state_transition"
    status_code = 409


class InvariantViolationError(DomainError):
    code = "invariant_violation"
    status_code = 500
