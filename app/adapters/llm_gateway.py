"""LLM gateway adapters: Gemini REST client and deterministic demo fallback."""

from typing import Any, cast

import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    stop_after_delay,
    wait_random_exponential,
)

from app.adapters.gemini_parser import (
    extract_gemini_json,
    parse_critique_report,
    parse_task_assignment,
    parse_work_artifact,
)
from app.adapters.prompts import (
    DEVILS_ADVOCATE_SYSTEM,
    MASTERMIND_SYSTEM,
    WORKHORSE_DRAFT_SYSTEM,
    WORKHORSE_REVISE_SYSTEM,
    build_devils_advocate_prompt,
    build_mastermind_prompt,
    build_workhorse_draft_prompt,
    build_workhorse_revise_prompt,
)
from app.adapters.simulated_gateway import SimulatedLlmGateway
from app.domain.errors import PlanningTimeoutError, UpstreamUnavailableError
from app.domain.models import (
    CritiqueIssue,
    CritiqueReport,
    EventBrief,
    TaskAssignment,
    WorkArtifact,
)

__all__ = ["GeminiLlmGateway", "SimulatedLlmGateway"]

GEMINI_TIMEOUT = httpx.Timeout(connect=5.0, read=25.0, write=10.0, pool=5.0)
GEMINI_TEMPERATURE = 0.3
RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}
DEFAULT_MODEL_CANDIDATES = (
    "gemini-flash-lite-latest",
    "gemini-3.1-flash-lite",
    "gemini-2.5-flash-lite",
    "gemini-flash-latest",
)


class _TransientUpstreamError(Exception):
    """Internal marker for retryable HTTP statuses."""


class _ModelNotFoundError(Exception):
    """Internal marker when a Gemini model ID returns HTTP 404."""


class GeminiLlmGateway:
    """Async Gemini API implementation of LlmGateway with timeouts and retries."""

    def __init__(
        self,
        api_key: str,
        model: str = "gemini-flash-lite-latest",
        client: httpx.AsyncClient | None = None,
    ) -> None:
        """Configure Gemini API credentials, model, and optional shared client."""
        self._api_key = api_key
        self._model = model
        self._external_client = client

    async def run_mastermind(self, brief: EventBrief) -> TaskAssignment:
        """Ask Mastermind to decompose the event brief into ordered steps."""
        raw = await self._call_json(MASTERMIND_SYSTEM, build_mastermind_prompt(brief))
        return parse_task_assignment(raw)

    async def run_workhorse_draft(
        self, brief: EventBrief, assignment: TaskAssignment
    ) -> WorkArtifact:
        """Ask Workhorse to build the initial schedule, budget, and checklist."""
        prompt = build_workhorse_draft_prompt(brief, assignment)
        raw = await self._call_json(WORKHORSE_DRAFT_SYSTEM, prompt)
        return parse_work_artifact(raw)

    async def run_workhorse_revise(
        self,
        brief: EventBrief,
        previous_artifact: WorkArtifact,
        issues: tuple[CritiqueIssue, ...],
    ) -> WorkArtifact:
        """Ask Workhorse to fix all flagged issues in a revised draft."""
        prompt = build_workhorse_revise_prompt(brief, previous_artifact, issues)
        raw = await self._call_json(WORKHORSE_REVISE_SYSTEM, prompt)
        return parse_work_artifact(raw)

    async def run_devils_advocate(
        self,
        brief: EventBrief,
        artifact: WorkArtifact,
        deterministic_issues: tuple[CritiqueIssue, ...],
    ) -> CritiqueReport:
        """Ask Devil's Advocate to audit Workhorse's draft for flaws and risks."""
        prompt = build_devils_advocate_prompt(brief, artifact, deterministic_issues)
        raw = await self._call_json(DEVILS_ADVOCATE_SYSTEM, prompt)
        return parse_critique_report(raw)

    def _candidate_models(self) -> tuple[str, ...]:
        """Return ordered unique model candidates starting with configured model."""
        ordered = [
            self._model,
            *(m for m in DEFAULT_MODEL_CANDIDATES if m != self._model),
        ]
        return tuple(ordered)

    async def _call_json(self, system_prompt: str, user_prompt: str) -> dict[str, Any]:
        """Call Gemini generateContent across fallback models and parse JSON."""
        payload = _build_gemini_payload(system_prompt, user_prompt)
        headers = {"x-goog-api-key": self._api_key, "Content-Type": "application/json"}
        for model in self._candidate_models():
            body = await self._try_model(model, headers, payload)
            if body is not None:
                self._model = model
                return extract_gemini_json(body)
        raise UpstreamUnavailableError(
            "No configured Gemini model endpoint was available",
            context={"models": list(self._candidate_models())},
        )

    async def _try_model(
        self, model: str, headers: dict[str, str], payload: dict[str, Any]
    ) -> dict[str, Any] | None:
        """Invoke one model endpoint, returning None on HTTP 404 for fallback."""
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent"
        )
        try:
            return await self._post_with_retry(url, headers, payload)
        except _ModelNotFoundError:
            return None
        except httpx.TimeoutException as exc:
            raise PlanningTimeoutError(
                "Gemini API request timed out", context={"model": model}
            ) from exc
        except (_TransientUpstreamError, httpx.HTTPError) as exc:
            raise UpstreamUnavailableError(
                "Gemini API request failed", context={"model": model}
            ) from exc

    @retry(
        retry=retry_if_exception_type(
            (httpx.TimeoutException, _TransientUpstreamError)
        ),
        stop=(stop_after_attempt(3) | stop_after_delay(35)),
        wait=wait_random_exponential(multiplier=0.5, max=4),
        reraise=True,
    )
    async def _post_with_retry(
        self, url: str, headers: dict[str, str], payload: dict[str, Any]
    ) -> dict[str, Any]:
        """Execute HTTP POST with explicit timeouts and bounded retries."""
        response = await self._send_post(url, headers, payload)
        if response.status_code == 404:
            raise _ModelNotFoundError(f"Gemini model returned HTTP 404: {url}")
        if response.status_code in RETRYABLE_STATUS_CODES:
            raise _TransientUpstreamError(f"Transient HTTP {response.status_code}")
        if response.status_code >= 400:
            raise UpstreamUnavailableError(
                f"Gemini API returned HTTP {response.status_code}"
            )
        return cast(dict[str, Any], response.json())

    async def _send_post(
        self, url: str, headers: dict[str, str], payload: dict[str, Any]
    ) -> httpx.Response:
        """Send an async HTTP POST using injected or ephemeral httpx client."""
        if self._external_client is not None:
            return await self._external_client.post(
                url, headers=headers, json=payload, timeout=GEMINI_TIMEOUT
            )
        async with httpx.AsyncClient(timeout=GEMINI_TIMEOUT) as client:
            return await client.post(url, headers=headers, json=payload)


def _build_gemini_payload(system_prompt: str, user_prompt: str) -> dict[str, Any]:
    """Construct the JSON body for Gemini generateContent."""
    return {
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "temperature": GEMINI_TEMPERATURE,
        },
    }
