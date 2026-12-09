"""RFC 9457 Problem Details exception handlers at the HTTP boundary."""

import structlog
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.domain.errors import AppError

PROBLEM_MEDIA_TYPE = "application/problem+json"
SECURITY_HEADERS = {
    "x-content-type-options": "nosniff",
    "x-frame-options": "DENY",
    "referrer-policy": "strict-origin-when-cross-origin",
}


def _request_id(request: Request) -> str:
    """Retrieve bound request_id safely."""
    return str(getattr(request.state, "request_id", "unknown"))


def _problem_response(
    request: Request,
    status: int,
    title: str,
    detail: str,
    type_uri: str,
    extra: dict[str, object] | None = None,
) -> JSONResponse:
    """Build an RFC 9457 application/problem+json response with security headers."""
    payload: dict[str, object] = {
        "type": type_uri,
        "title": title,
        "status": status,
        "detail": detail,
        "instance": request.url.path,
        "request_id": _request_id(request),
        **(extra or {}),
    }
    return JSONResponse(
        status_code=status,
        media_type=PROBLEM_MEDIA_TYPE,
        headers=SECURITY_HEADERS,
        content=payload,
    )


async def handle_app_error(request: Request, exc: Exception) -> JSONResponse:
    """Handle domain AppError subclasses."""
    app_exc = exc if isinstance(exc, AppError) else AppError(str(exc))
    return _problem_response(
        request,
        status=app_exc.status,
        title=type(app_exc).__name__,
        detail=app_exc.message,
        type_uri=app_exc.type_uri,
    )


async def handle_validation_error(request: Request, exc: Exception) -> JSONResponse:
    """Handle FastAPI request schema validation errors."""
    val_exc = exc if isinstance(exc, RequestValidationError) else None
    errors = [
        {
            "loc": list(err.get("loc", ())),
            "msg": err.get("msg", "Invalid value"),
            "type": err.get("type", "value_error"),
        }
        for err in (val_exc.errors() if val_exc is not None else [])
    ]
    return _problem_response(
        request,
        status=422,
        title="RequestValidationError",
        detail="One or more input fields are invalid.",
        type_uri="https://agent-trio.example/problems/request-validation",
        extra={"errors": errors},
    )


async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    """Log unhandled exceptions and return an opaque 500 problem payload."""
    structlog.get_logger("http.error").exception("unhandled_exception", exc_info=exc)
    return _problem_response(
        request,
        status=500,
        title="InternalServerError",
        detail="An unexpected internal error occurred.",
        type_uri="https://agent-trio.example/problems/internal",
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Register boundary exception handlers on the FastAPI application."""
    app.add_exception_handler(AppError, handle_app_error)
    app.add_exception_handler(RequestValidationError, handle_validation_error)
    app.add_exception_handler(Exception, handle_unexpected_error)
