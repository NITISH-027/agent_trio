"""LLM gateway adapters: Gemini REST client and deterministic demo fallback."""

import json
import math
from typing import Any, cast

import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    stop_after_delay,
    wait_random_exponential,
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
    AssignedStep,
    BudgetItem,
    ChecklistItem,
    CritiqueIssue,
    CritiqueReport,
    EventBrief,
    IssueSeverity,
    ScheduleItem,
    TaskAssignment,
    TaskPriority,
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
        steps = tuple(
            AssignedStep(
                step_id=str(item.get("step_id", f"S{idx}")),
                objective=str(item.get("objective", "")),
                constraints=str(item.get("constraints", "")),
            )
            for idx, item in enumerate(_as_dict_list(raw.get("steps")), start=1)
        )
        return TaskAssignment(
            strategy_summary=str(raw.get("strategy_summary", "Event plan strategy")),
            steps=steps,
        )

    async def run_workhorse_draft(
        self, brief: EventBrief, assignment: TaskAssignment
    ) -> WorkArtifact:
        """Ask Workhorse to build the initial schedule, budget, and checklist."""
        raw = await self._call_json(
            WORKHORSE_DRAFT_SYSTEM, build_workhorse_draft_prompt(brief, assignment)
        )
        return _parse_work_artifact(raw)

    async def run_workhorse_revise(
        self,
        brief: EventBrief,
        previous_artifact: WorkArtifact,
        issues: tuple[CritiqueIssue, ...],
    ) -> WorkArtifact:
        """Ask Workhorse to fix all flagged issues in a revised draft."""
        raw = await self._call_json(
            WORKHORSE_REVISE_SYSTEM,
            build_workhorse_revise_prompt(brief, previous_artifact, issues),
        )
        return _parse_work_artifact(raw)

    async def run_devils_advocate(
        self,
        brief: EventBrief,
        artifact: WorkArtifact,
        deterministic_issues: tuple[CritiqueIssue, ...],
    ) -> CritiqueReport:
        """Ask Devil's Advocate to audit Workhorse's draft for flaws and risks."""
        prompt = build_devils_advocate_prompt(brief, artifact, deterministic_issues)
        raw = await self._call_json(DEVILS_ADVOCATE_SYSTEM, prompt)
        issues = tuple(
            _parse_critique_issue(item) for item in _as_dict_list(raw.get("issues"))
        )
        return CritiqueReport(
            is_approved=bool(raw.get("is_approved", False)),
            summary=str(raw.get("summary", "Audit completed.")),
            issues=issues,
        )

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
                return _extract_gemini_json(body)
        raise UpstreamUnavailableError(
            "No configured Gemini model endpoint was available",
            context={"models": list(self._candidate_models())},
        )

    async def _try_model(
        self, model: str, headers: dict[str, str], payload: dict[str, Any]
    ) -> dict[str, Any] | None:
        """Invoke one model endpoint, returning None on HTTP 404 for fallback."""
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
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


def _extract_gemini_json(body: dict[str, Any]) -> dict[str, Any]:
    """Extract and parse JSON text from Gemini's candidates payload."""
    try:
        candidates = body["candidates"]
        text = candidates[0]["content"]["parts"][0]["text"]
        parsed = json.loads(text)
    except (KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
        raise UpstreamUnavailableError(
            "Gemini returned malformed JSON structure"
        ) from exc

    if not isinstance(parsed, dict):
        raise UpstreamUnavailableError("Gemini JSON root must be an object")
    return parsed


def _parse_critique_issue(item: dict[str, Any]) -> CritiqueIssue:
    """Convert an untyped critique issue object into a CritiqueIssue."""
    return CritiqueIssue(
        severity=_normalize_severity(item.get("severity")),
        category=str(item.get("category", "risk")),
        description=str(item.get("description", "Issue detected")),
        fix_instruction=str(item.get("fix_instruction", "Revise draft")),
    )


def _parse_work_artifact(raw: dict[str, Any]) -> WorkArtifact:
    """Convert untyped JSON dict into a typed WorkArtifact."""
    return WorkArtifact(
        schedule=_parse_schedule_items(raw.get("schedule")),
        budget=_parse_budget_items(raw.get("budget")),
        checklist=_parse_checklist_items(raw.get("checklist")),
    )


def _parse_schedule_items(raw_items: object) -> tuple[ScheduleItem, ...]:
    """Parse schedule items from JSON list."""
    return tuple(
        ScheduleItem(
            start_time=str(item.get("start_time", "09:00")),
            end_time=str(item.get("end_time", "10:00")),
            title=str(item.get("title", "Session")),
            owner=str(item.get("owner", "Coordinator")),
            notes=str(item.get("notes", "")),
        )
        for item in _as_dict_list(raw_items)
    )


def _parse_budget_items(raw_items: object) -> tuple[BudgetItem, ...]:
    """Parse budget items from JSON list."""
    return tuple(
        BudgetItem(
            category=str(item.get("category", "General")),
            allocated_amount=_to_float(item.get("allocated_amount", 0.0)),
            rationale=str(item.get("rationale", "")),
        )
        for item in _as_dict_list(raw_items)
    )


def _parse_checklist_items(raw_items: object) -> tuple[ChecklistItem, ...]:
    """Parse checklist items from JSON list."""
    return tuple(
        ChecklistItem(
            task=str(item.get("task", "Prepare item")),
            due_timing=str(item.get("due_timing", "1 week before")),
            priority=_normalize_priority(item.get("priority")),
        )
        for item in _as_dict_list(raw_items)
    )


def _as_dict_list(value: object) -> list[dict[str, Any]]:
    """Safely coerce a JSON field into a list of dicts."""
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _to_float(value: object) -> float:
    """Safely convert finite numeric JSON values to float."""
    if isinstance(value, bool):
        raise UpstreamUnavailableError("Gemini returned boolean for numeric budget")
    if isinstance(value, (int, float)):
        parsed = float(value)
    elif isinstance(value, str):
        try:
            parsed = float(value)
        except ValueError as exc:
            raise UpstreamUnavailableError(
                f"Gemini returned invalid numeric value: {value!r}"
            ) from exc
    else:
        raise UpstreamUnavailableError("Gemini returned non-numeric budget amount")
    if not math.isfinite(parsed):
        raise UpstreamUnavailableError("Gemini returned non-finite numeric amount")
    return parsed


def _normalize_severity(value: object) -> IssueSeverity:
    """Normalize critique severity to allowed literals."""
    return "warning" if str(value).lower() == "warning" else "blocker"


def _normalize_priority(value: object) -> TaskPriority:
    """Normalize checklist priority to allowed literals."""
    lowered = str(value).lower()
    if lowered == "high":
        return "high"
    if lowered == "low":
        return "low"
    return "medium"
