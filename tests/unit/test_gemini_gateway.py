"""Unit tests for GeminiLlmGateway using httpx.MockTransport."""

import asyncio
import json

import httpx
import pytest

from app.adapters.llm_gateway import GeminiLlmGateway
from app.domain.errors import PlanningTimeoutError, UpstreamUnavailableError
from app.domain.models import (
    AssignedStep,
    BudgetItem,
    ChecklistItem,
    CritiqueIssue,
    EventBrief,
    ScheduleItem,
    TaskAssignment,
    WorkArtifact,
)


def _brief() -> EventBrief:
    return EventBrief("Tech Meetup", "2026-12-20", 10000.0, 40)


def _mock_client(handler: object) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))  # type: ignore[arg-type]


def _gemini_ok(payload: dict[str, object]) -> httpx.Response:
    return httpx.Response(
        200,
        json={"candidates": [{"content": {"parts": [{"text": json.dumps(payload)}]}}]},
    )


def test_gemini_gateway_parses_all_agent_responses() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode())
        system_text = body["system_instruction"]["parts"][0]["text"]
        if system_text.startswith("You are MASTERMIND"):
            return _gemini_ok(
                {
                    "strategy_summary": "Focused meetup",
                    "steps": [
                        {"step_id": "S1", "objective": "Plan", "constraints": "Budget"}
                    ],
                }
            )
        if system_text.startswith("You are WORKHORSE"):
            return _gemini_ok(
                {
                    "schedule": [
                        {
                            "start_time": "10:00",
                            "end_time": "11:00",
                            "title": "Talk",
                            "owner": "Host",
                        }
                    ],
                    "budget": [
                        {
                            "category": "Snacks",
                            "allocated_amount": 4000,
                            "rationale": "Coffee",
                        }
                    ],
                    "checklist": [
                        {
                            "task": "Book room",
                            "due_timing": "1 week before",
                            "priority": "high",
                        }
                    ],
                }
            )
        return _gemini_ok({"is_approved": True, "summary": "Looks solid", "issues": []})

    async def run() -> None:
        async with _mock_client(handler) as client:
            gw = GeminiLlmGateway("fake-key", client=client)
            assignment = await gw.run_mastermind(_brief())
            assert assignment.strategy_summary == "Focused meetup"
            draft = await gw.run_workhorse_draft(
                _brief(),
                TaskAssignment("s", (AssignedStep("S1", "o", "c"),)),
            )
            assert len(draft.schedule) == 1
            revised = await gw.run_workhorse_revise(
                _brief(),
                draft,
                (CritiqueIssue("warning", "risk", "desc", "fix"),),
            )
            assert len(revised.budget) == 1
            critique = await gw.run_devils_advocate(_brief(), draft, ())
            assert critique.is_approved is True

    asyncio.run(run())


def test_gemini_gateway_maps_timeout_to_planning_timeout_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out", request=request)

    async def run() -> None:
        async with _mock_client(handler) as client:
            gw = GeminiLlmGateway("fake-key", client=client)
            with pytest.raises(PlanningTimeoutError):
                await gw.run_mastermind(_brief())

    asyncio.run(run())


def test_gemini_gateway_maps_bad_json_to_upstream_unavailable() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        del request
        return httpx.Response(200, json={"candidates": []})

    async def run() -> None:
        async with _mock_client(handler) as client:
            gw = GeminiLlmGateway("fake-key", client=client)
            with pytest.raises(UpstreamUnavailableError):
                await gw.run_mastermind(_brief())

    asyncio.run(run())


def test_gemini_gateway_maps_400_to_upstream_unavailable() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        del request
        return httpx.Response(400, json={"error": "bad key"})

    async def run() -> None:
        async with _mock_client(handler) as client:
            gw = GeminiLlmGateway("fake-key", client=client)
            with pytest.raises(UpstreamUnavailableError):
                await gw.run_devils_advocate(
                    _brief(),
                    WorkArtifact(
                        (ScheduleItem("10:00", "11:00", "A", "B"),),
                        (BudgetItem("X", 100.0, "Y"),),
                        (ChecklistItem("T", "Now", "low"),),
                    ),
                    (),
                )

    asyncio.run(run())


@pytest.mark.parametrize(
    "payload_text",
    [
        "not json at all",
        "[1, 2, 3]",
        (
            '{"schedule": [], "budget": '
            '[{"category": "Hall", "allocated_amount": "bad"}], "checklist": []}'
        ),
        (
            '{"schedule": [], "budget": '
            '[{"category": "Hall", "allocated_amount": "nan"}], "checklist": []}'
        ),
    ],
)
def test_gemini_gateway_rejects_malformed_or_non_finite_json(payload_text: str) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        del request
        body = {"candidates": [{"content": {"parts": [{"text": payload_text}]}}]}
        return httpx.Response(200, json=body)

    async def run() -> None:
        async with _mock_client(handler) as client:
            gw = GeminiLlmGateway("fake-key", client=client)
            with pytest.raises(UpstreamUnavailableError):
                await gw.run_workhorse_draft(
                    _brief(),
                    TaskAssignment("Plan", (AssignedStep("S1", "Obj", "Const"),)),
                )

    asyncio.run(run())


def test_gemini_gateway_falls_back_on_404_and_fails_when_all_404() -> None:
    calls: list[str] = []

    def fallback_handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        if len(calls) == 1:
            return httpx.Response(404, json={"error": "not found"})
        payload = {"strategy_summary": "Fallback worked", "steps": []}
        return httpx.Response(
            200,
            json={
                "candidates": [{"content": {"parts": [{"text": json.dumps(payload)}]}}]
            },
        )

    def all_404_handler(request: httpx.Request) -> httpx.Response:
        del request
        return httpx.Response(404, json={"error": "gone"})

    async def run() -> None:
        async with _mock_client(fallback_handler) as client:
            gw = GeminiLlmGateway("fake-key", model="retired-model", client=client)
            res = await gw.run_mastermind(_brief())
            assert res.strategy_summary == "Fallback worked"
            assert len(calls) == 2

        async with _mock_client(all_404_handler) as client:
            gw = GeminiLlmGateway("fake-key", model="retired-model", client=client)
            with pytest.raises(UpstreamUnavailableError):
                await gw.run_mastermind(_brief())

    asyncio.run(run())


def test_gemini_gateway_rejects_boolean_and_non_numeric_budget() -> None:
    for bad in ("true", "{}"):
        raw_json = (
            '{"schedule": [], "budget": [{"category": "Hall", '
            f'"allocated_amount": {bad}'
            '}], "checklist": []}'
        )

        def handler(request: httpx.Request, txt: str = raw_json) -> httpx.Response:
            del request
            return httpx.Response(
                200,
                json={"candidates": [{"content": {"parts": [{"text": txt}]}}]},
            )

        async def run(h=handler) -> None:
            async with _mock_client(h) as client:
                gw = GeminiLlmGateway("fake-key", client=client)
                with pytest.raises(UpstreamUnavailableError):
                    await gw.run_workhorse_draft(
                        _brief(),
                        TaskAssignment("Plan", (AssignedStep("S1", "O", "C"),)),
                    )

        asyncio.run(run())
