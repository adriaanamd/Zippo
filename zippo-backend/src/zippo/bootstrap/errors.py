"""Consistent JSON error envelope mapping DomainError and validation exceptions (PRD 9.5)."""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from zippo.shared.domain.exceptions import DomainError


class ErrorBody(BaseModel):
    code: str
    message: str
    request_id: str | None = None
    details: dict[str, object] = {}


class ErrorEnvelope(BaseModel):
    error: ErrorBody


def register_exception_handlers(app: FastAPI) -> None:
    """Attach domain and request-validation exception handlers."""

    @app.exception_handler(DomainError)
    async def handle_domain_error(request: Request, exc: DomainError) -> JSONResponse:
        request_id = getattr(request.state, "request_id", None)
        body = ErrorEnvelope(
            error=ErrorBody(
                code=exc.code,
                message=exc.message,
                request_id=request_id,
                details=exc.details,
            )
        )
        return JSONResponse(status_code=exc.status_code, content=body.model_dump())

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        request_id = getattr(request.state, "request_id", None)
        body = ErrorEnvelope(
            error=ErrorBody(
                code="request_validation_error",
                message="Request payload failed validation",
                request_id=request_id,
                details={"errors": exc.errors()},
            )
        )
        return JSONResponse(status_code=422, content=body.model_dump())
