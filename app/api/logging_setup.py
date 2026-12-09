"""Structured logging configuration and canonical request-line middleware."""

import logging
import sys
import time
import uuid
from collections.abc import Awaitable, Callable

import structlog
from fastapi import Request, Response

from app.api.config import get_settings

_SECURITY_HEADERS = {
    "x-content-type-options": "nosniff",
    "x-frame-options": "DENY",
    "referrer-policy": "strict-origin-when-cross-origin",
}


def configure_logging() -> None:
    """Configure structlog for console (TTY) or JSON (production) output."""
    level_name = get_settings().log_level.upper()
    level = getattr(logging, level_name, logging.INFO)
    renderer: structlog.types.Processor = (
        structlog.dev.ConsoleRenderer()
        if sys.stderr.isatty()
        else structlog.processors.JSONRenderer()
    )
    structlog.configure(
        wrapper_class=structlog.make_filtering_bound_logger(level),
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            renderer,
        ],
    )


async def canonical_request_logging(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    """Bind request_id, attach security headers, and log one canonical line."""
    request_id = _bind_request_id(request)
    start = time.perf_counter()
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        response.headers["x-request-id"] = request_id
        for header, value in _SECURITY_HEADERS.items():
            response.headers.setdefault(header, value)
        return response
    finally:
        _log_request(request, status_code, start)


def _bind_request_id(request: Request) -> str:
    """Attach a per-request correlation ID to request state and structlog."""
    request_id = request.headers.get("x-request-id") or uuid.uuid4().hex[:12]
    request.state.request_id = request_id
    structlog.contextvars.clear_contextvars()
    structlog.contextvars.bind_contextvars(request_id=request_id)
    return request_id


def _log_request(request: Request, status_code: int, start: float) -> None:
    """Emit a single structured access log record."""
    duration_ms = round((time.perf_counter() - start) * 1000, 2)
    structlog.get_logger("http.access").info(
        "request",
        method=request.method,
        path=request.url.path,
        status=status_code,
        duration_ms=duration_ms,
    )
