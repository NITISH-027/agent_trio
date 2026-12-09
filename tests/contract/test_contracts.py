"""OpenAPI contract tests powered by Schemathesis."""

from collections.abc import Iterator

import pytest
import schemathesis
from hypothesis import settings
from schemathesis.checks import not_a_server_error

from app.adapters.llm_gateway import SimulatedLlmGateway
from app.api.dependencies import get_orchestrator
from app.application.orchestrator import EventTrioOrchestrator
from app.main import app

schema = schemathesis.openapi.from_asgi("/openapi.json", app=app)


@pytest.fixture(autouse=True)
def override_orchestrator() -> Iterator[None]:
    """Use deterministic SimulatedLlmGateway during OpenAPI fuzzing."""
    app.dependency_overrides[get_orchestrator] = lambda: EventTrioOrchestrator(
        SimulatedLlmGateway()
    )
    yield
    app.dependency_overrides.clear()


@schema.parametrize()
@settings(max_examples=12, deadline=None)
def test_openapi_contract_never_returns_server_error(
    case: schemathesis.Case,
) -> None:
    response = case.call()
    assert response.status_code in {200, 400, 404, 405, 422}
    case.validate_response(response, checks=(not_a_server_error,))
