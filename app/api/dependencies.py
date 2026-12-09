"""FastAPI dependency providers decoupled from concrete adapters."""

from collections.abc import Callable
from typing import cast

from fastapi import Request

from app.application.orchestrator import EventTrioOrchestrator


def get_orchestrator(request: Request) -> EventTrioOrchestrator:
    """Resolve EventTrioOrchestrator from the application container."""
    factory = cast(
        Callable[[], EventTrioOrchestrator],
        request.app.state.orchestrator_factory,
    )
    return factory()


def get_prompts(request: Request) -> dict[str, str]:
    """Resolve system prompt catalog from the application container."""
    return cast(dict[str, str], request.app.state.prompt_catalog)
