"""HTTP and Server-Sent Events routes for the Agent Trio Event Planner."""

import asyncio
import json
from collections.abc import AsyncIterator
from dataclasses import asdict
from typing import Annotated

from fastapi import APIRouter, Depends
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
    prompts: Annotated[dict[str, str], Depends(get_prompts)],
) -> PromptCatalogResponse:
    """Expose the structured Agent Trio system prompts."""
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
    brief = payload.to_domain()

    async def event_stream() -> AsyncIterator[str]:
        queue: asyncio.Queue[str | None] = asyncio.Queue()

        async def on_trace(event: AgentTraceEvent) -> None:
            data = json.dumps(asdict(event))
            await queue.put(f"event: trace\ndata: {data}\n\n")

        async def run_pipeline() -> None:
            try:
                plan = await orchestrator.execute(brief, on_trace=on_trace)
                final_json = EventPlanResponse.from_domain(plan).model_dump_json()
                await queue.put(f"event: complete\ndata: {final_json}\n\n")
            except AppError as exc:
                err_json = json.dumps(
                    {
                        "status": exc.status,
                        "title": type(exc).__name__,
                        "detail": exc.message,
                    }
                )
                await queue.put(f"event: error\ndata: {err_json}\n\n")
            finally:
                await queue.put(None)

        task = asyncio.create_task(run_pipeline())
        try:
            while True:
                chunk = await queue.get()
                if chunk is None:
                    break
                yield chunk
        finally:
            if not task.done():
                task.cancel()

    return StreamingResponse(event_stream(), media_type="text/event-stream")
