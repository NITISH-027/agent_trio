"""HTTP and Server-Sent Events routes for the Agent Trio Event Planner."""

import asyncio
import json
from collections.abc import AsyncIterator
from dataclasses import asdict
from typing import Annotated

import structlog
from fastapi import APIRouter, Depends, Response
from fastapi.responses import StreamingResponse

from app.api.config import get_settings
from app.api.dependencies import get_orchestrator, get_prompts
from app.api.schemas import (
    EventBriefRequest,
    EventPlanResponse,
    HealthResponse,
    PromptCatalogResponse,
)
from app.application.orchestrator import EventTrioOrchestrator
from app.domain.errors import AppError
from app.domain.models import AgentTraceEvent

router = APIRouter()
OrchestratorDep = Annotated[EventTrioOrchestrator, Depends(get_orchestrator)]


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Return service readiness and active LLM mode."""
    settings = get_settings()
    mode = "gemini" if settings.gemini_api_key.strip() else "demo"
    return HealthResponse(status="ok", mode=mode)


@router.get("/api/prompts", response_model=PromptCatalogResponse)
async def read_prompts(
    response: Response,
    prompts: Annotated[dict[str, str], Depends(get_prompts)],
) -> PromptCatalogResponse:
    """Expose the structured Agent Trio system prompts."""
    response.headers["cache-control"] = "public, max-age=3600"
    return PromptCatalogResponse(prompts=prompts)


@router.post("/api/plan", response_model=EventPlanResponse)
async def create_plan(
    payload: EventBriefRequest,
    orchestrator: OrchestratorDep,
) -> EventPlanResponse:
    """Run the Agent Trio synchronously and return the verified event plan."""
    plan = await orchestrator.execute(payload.to_domain())
    return EventPlanResponse.from_domain(plan)


@router.post(
    "/api/plan/stream",
    responses={
        200: {
            "description": "Server-Sent Events stream of Agent Trio trace events",
            "content": {"text/event-stream": {"schema": {"type": "string"}}},
        }
    },
)
async def stream_plan(
    payload: EventBriefRequest,
    orchestrator: OrchestratorDep,
) -> StreamingResponse:
    """Stream live Agent Trio trace events via Server-Sent Events (SSE)."""
    return StreamingResponse(
        _stream_events(payload, orchestrator), media_type="text/event-stream"
    )


async def _stream_events(
    payload: EventBriefRequest, orchestrator: EventTrioOrchestrator
) -> AsyncIterator[str]:
    """Drive orchestrator execution into an async SSE chunk generator."""
    queue: asyncio.Queue[str | None] = asyncio.Queue()
    task = asyncio.create_task(_run_stream_pipeline(payload, orchestrator, queue))
    try:
        while (chunk := await queue.get()) is not None:
            yield chunk
    finally:
        if not task.done():
            task.cancel()


def _sse_frame(event_name: str, data_json: str) -> str:
    """Format a single Server-Sent Events frame."""
    return f"event: {event_name}\ndata: {data_json}\n\n"


async def _run_stream_pipeline(
    payload: EventBriefRequest,
    orchestrator: EventTrioOrchestrator,
    queue: asyncio.Queue[str | None],
) -> None:
    """Run orchestrator and enqueue SSE trace, complete, or error frames."""

    async def on_trace(event: AgentTraceEvent) -> None:
        await queue.put(_sse_frame("trace", json.dumps(asdict(event))))

    try:
        plan = await orchestrator.execute(payload.to_domain(), on_trace=on_trace)
        await queue.put(
            _sse_frame(
                "complete", EventPlanResponse.from_domain(plan).model_dump_json()
            )
        )
    except AppError as exc:
        err = {"status": exc.status, "title": type(exc).__name__, "detail": exc.message}
        await queue.put(_sse_frame("error", json.dumps(err)))
    except Exception as exc:  # noqa: BLE001 - top-level SSE boundary maps fatal errors to client event
        structlog.get_logger("http.sse").exception("sse_unhandled_error", exc_info=exc)
        err = {
            "status": 500,
            "title": "InternalServerError",
            "detail": "An unexpected internal error occurred.",
        }
        await queue.put(_sse_frame("error", json.dumps(err)))
    finally:
        await queue.put(None)
