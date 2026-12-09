"""FastAPI application factory, composition root, and static SPA mount."""

from pathlib import Path

import structlog
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.adapters.llm_gateway import GeminiLlmGateway, SimulatedLlmGateway
from app.adapters.prompts import get_prompt_catalog
from app.api.config import get_settings
from app.api.errors import register_exception_handlers
from app.api.logging_setup import canonical_request_logging, configure_logging
from app.api.routes import router
from app.application.orchestrator import EventTrioOrchestrator
from app.application.ports import LlmGateway

STATIC_DIR = Path(__file__).resolve().parent / "static"


def _build_orchestrator() -> EventTrioOrchestrator:
    """Wire configured LlmGateway into EventTrioOrchestrator."""
    settings = get_settings()
    gateway: LlmGateway
    if settings.gemini_api_key.strip():
        gateway = GeminiLlmGateway(
            api_key=settings.gemini_api_key.strip(),
            model=settings.gemini_model,
        )
    else:
        gateway = SimulatedLlmGateway()
    return EventTrioOrchestrator(llm_gateway=gateway)


def create_app() -> FastAPI:
    """Construct and configure the FastAPI application."""
    configure_logging()
    if not get_settings().gemini_api_key.strip():
        structlog.get_logger("startup").warning(
            "gemini_api_key_missing",
            detail="GEMINI_API_KEY is not set in environment; running in demo mode.",
        )
    application = FastAPI(
        title="The Agent Trio — AI Event Planner",
        version="0.1.0",
        description="Mastermind, Workhorse, and Devil's Advocate event planner.",
    )
    application.state.orchestrator_factory = _build_orchestrator
    application.state.prompt_catalog = get_prompt_catalog()
    application.middleware("http")(canonical_request_logging)
    register_exception_handlers(application)
    application.include_router(router)
    if STATIC_DIR.is_dir():
        application.mount(
            "/", StaticFiles(directory=str(STATIC_DIR), html=True), name="spa"
        )
    return application


app = create_app()
