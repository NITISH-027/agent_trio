"""RFC 9457 Problem Details exception handlers at the HTTP boundary."""

import structlog
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.domain.errors import AppError

PROBLEM_MEDIA_TYPE = "application/problem+json"


def _request_id(request: Request) -> str:
    """Retrieve bound request_id safely."""
    return str(getattr(request.state, "request_id", "unknown"))


def register_exception_handlers(app: FastAPI) -> None:
    """Register boundary exception handlers on the FastAPI application."""

    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status,
            media_type=PROBLEM_MEDIA_TYPE,
            content={
                "type": exc.type_uri,
                "title": type(exc).__name__,
                "status": exc.status,
                "detail": exc.message,
                "instance": request.url.path,
                "request_id": _request_id(request),
            },
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            media_type=PROBLEM_MEDIA_TYPE,
            content={
                "type": "https://agent-trio.example/problems/request-validation",
                "title": "RequestValidationError",
                "status": 422,
                "detail": "One or more input fields are invalid.",
                "instance": request.url.path,
                "request_id": _request_id(request),
                "errors": [
                    {
                        "loc": list(err.get("loc", ())),
                        "msg": err.get("msg", "Invalid value"),
                        "type": err.get("type", "value_error"),
                    }
                    for err in exc.errors()
                ],
            },
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        log = structlog.get_logger("http.error")
        log.exception("unhandled_exception", exc_info=exc)
        return JSONResponse(
            status_code=500,
            media_type=PROBLEM_MEDIA_TYPE,
            content={
                "type": "https://agent-trio.example/problems/internal",
                "title": "InternalServerError",
                "status": 500,
                "detail": "An unexpected internal error occurred.",
                "instance": request.url.path,
                "request_id": _request_id(request),
            },
        )
