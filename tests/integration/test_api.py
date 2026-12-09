"""Integration tests for FastAPI routes, SSE stream, and RFC 9457 errors."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.adapters.llm_gateway import SimulatedLlmGateway
from app.api.dependencies import get_orchestrator
from app.application.orchestrator import EventTrioOrchestrator
from app.domain.errors import UpstreamUnavailableError
from app.domain.models import EventBrief, EventPlan
from app.main import app


class FailingOrchestrator(EventTrioOrchestrator):
    """Test double that forces an UpstreamUnavailable error."""

    async def execute(self, brief: EventBrief, on_trace=None) -> EventPlan:  # type: ignore[override]
        del brief, on_trace
        raise UpstreamUnavailableError("Simulated Gemini outage")


@pytest.fixture
def client() -> Iterator[TestClient]:
    """Provide TestClient with SimulatedLlmGateway and clean teardown."""
    app.dependency_overrides[get_orchestrator] = lambda: EventTrioOrchestrator(
        SimulatedLlmGateway()
    )
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_health_and_prompts_endpoints(client: TestClient) -> None:
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    prompts = client.get("/api/prompts")
    assert prompts.status_code == 200
    assert "mastermind" in prompts.json()["prompts"]


def test_create_plan_returns_verified_plan(client: TestClient) -> None:
    response = client.post(
        "/api/plan",
        json={
            "event_type": "Birthday Party",
            "event_date": "2026-12-28",
            "total_budget": 15000,
            "guest_count": 30,
            "currency": "INR",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["final_critique"]["is_approved"] is True
    assert len(data["artifact"]["schedule"]) >= 1
    assert len(data["artifact"]["budget"]) >= 1
    assert len(data["artifact"]["checklist"]) >= 1


def test_stream_plan_emits_trace_and_complete_events(client: TestClient) -> None:
    response = client.post(
        "/api/plan/stream",
        json={
            "event_type": "Tech Workshop",
            "event_date": "2026-12-28",
            "total_budget": 25000,
            "guest_count": 60,
        },
    )
    assert response.status_code == 200
    body = response.text
    assert "event: trace" in body
    assert "event: complete" in body


def test_invalid_payload_returns_rfc9457_problem_json(client: TestClient) -> None:
    response = client.post(
        "/api/plan",
        json={
            "event_type": "",
            "event_date": "bad-date",
            "total_budget": -10,
            "guest_count": 0,
        },
    )
    assert response.status_code == 422
    assert response.headers["content-type"].startswith("application/problem+json")
    assert "request_id" in response.json()


def test_upstream_failure_returns_503_problem_json(client: TestClient) -> None:
    app.dependency_overrides[get_orchestrator] = lambda: FailingOrchestrator(
        SimulatedLlmGateway()
    )
    response = client.post(
        "/api/plan",
        json={
            "event_type": "Workshop",
            "event_date": "2026-12-28",
            "total_budget": 10000,
            "guest_count": 20,
        },
    )
    assert response.status_code == 503
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["title"] == "UpstreamUnavailableError"


class TimeoutOrchestrator(EventTrioOrchestrator):
    """Test double that forces a PlanningTimeoutError."""

    async def execute(self, brief: EventBrief, on_trace=None) -> EventPlan:  # type: ignore[override]
        del brief, on_trace
        from app.domain.errors import PlanningTimeoutError

        raise PlanningTimeoutError("Simulated Gemini timeout")


def test_timeout_returns_504_and_sse_error_event(client: TestClient) -> None:
    app.dependency_overrides[get_orchestrator] = lambda: TimeoutOrchestrator(
        SimulatedLlmGateway()
    )
    payload = {
        "event_type": "Workshop",
        "event_date": "2026-12-28",
        "total_budget": 10000,
        "guest_count": 20,
    }
    resp = client.post("/api/plan", json=payload)
    assert resp.status_code == 504
    assert resp.headers["content-type"].startswith("application/problem+json")
    assert resp.json()["title"] == "PlanningTimeoutError"

    stream_resp = client.post("/api/plan/stream", json=payload)
    assert stream_resp.status_code == 200
    assert "event: error" in stream_resp.text
    assert "504" in stream_resp.text


def test_past_date_and_huge_guest_count_return_422(client: TestClient) -> None:
    resp = client.post(
        "/api/plan",
        json={
            "event_type": "Tech Fest",
            "event_date": "2020-01-01",
            "total_budget": 10000,
            "guest_count": 2_000_000,
        },
    )
    assert resp.status_code == 422
    assert resp.headers["content-type"].startswith("application/problem+json")


class CrashingOrchestrator(EventTrioOrchestrator):
    """Test double that raises an unexpected non-AppError exception."""

    async def execute(self, brief: EventBrief, on_trace=None) -> EventPlan:  # type: ignore[override]
        del brief, on_trace
        raise RuntimeError("Unexpected crash")


def test_unexpected_exception_returns_opaque_500_and_sse_error(
    client: TestClient,
) -> None:
    app.dependency_overrides[get_orchestrator] = lambda: CrashingOrchestrator(
        SimulatedLlmGateway()
    )
    payload = {
        "event_type": "Workshop",
        "event_date": "2026-12-28",
        "total_budget": 10000,
        "guest_count": 20,
    }
    with TestClient(app, raise_server_exceptions=False) as safe_client:
        health = safe_client.get("/health")
        assert health.headers["x-content-type-options"] == "nosniff"
        resp = safe_client.post("/api/plan", json=payload)
        assert resp.status_code == 500
        assert resp.headers["content-type"].startswith("application/problem+json")
        assert resp.json()["title"] == "InternalServerError"

        sse = safe_client.post("/api/plan/stream", json=payload)
        assert sse.status_code == 200
        assert "event: error" in sse.text
        assert "InternalServerError" in sse.text
