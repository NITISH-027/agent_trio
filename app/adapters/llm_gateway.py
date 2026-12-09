"""LLM gateway adapters: Gemini REST client and deterministic demo fallback."""

import json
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

GEMINI_TIMEOUT = httpx.Timeout(connect=5.0, read=25.0, write=10.0, pool=5.0)
RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}
DEFAULT_MODEL_CANDIDATES = (
    "gemini-flash-latest",
    "gemini-2.5-flash",
    "gemini-2.0-flash",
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
        model: str = "gemini-flash-latest",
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
                step_id=str(item.get("step_id", f"S{idx + 1}")),
                objective=str(item.get("objective", "")),
                constraints=str(item.get("constraints", "")),
            )
            for idx, item in enumerate(_as_list(raw.get("steps")))
        )
        return TaskAssignment(
            strategy_summary=str(raw.get("strategy_summary", "Structured event plan.")),
            steps=steps,
        )

    async def run_workhorse_draft(
        self, brief: EventBrief, assignment: TaskAssignment
    ) -> WorkArtifact:
        """Ask Workhorse to draft the initial schedule, budget, and checklist."""
        raw = await self._call_json(
            WORKHORSE_DRAFT_SYSTEM,
            build_workhorse_draft_prompt(brief, assignment),
        )
        return _parse_work_artifact(raw)

    async def run_workhorse_revise(
        self,
        brief: EventBrief,
        previous_artifact: WorkArtifact,
        issues: tuple[CritiqueIssue, ...],
    ) -> WorkArtifact:
        """Ask Workhorse to revise the draft to resolve all critique issues."""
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
        """Ask Devil's Advocate to audit the draft and deterministic findings."""
        raw = await self._call_json(
            DEVILS_ADVOCATE_SYSTEM,
            build_devils_advocate_prompt(brief, artifact, deterministic_issues),
        )
        issues = tuple(
            CritiqueIssue(
                severity=_normalize_severity(item.get("severity")),
                category=str(item.get("category", "general_risk")),
                description=str(item.get("description", "")),
                fix_instruction=str(item.get("fix_instruction", "")),
            )
            for item in _as_list(raw.get("issues"))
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
        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "responseMimeType": "application/json",
                "temperature": 0.3,
            },
        }
        headers = {"x-goog-api-key": self._api_key, "Content-Type": "application/json"}
        for model in self._candidate_models():
            url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{model}:generateContent"
            )
            try:
                body = await self._post_with_retry(url, headers, payload)
                self._model = model
                return _extract_gemini_json(body)
            except _ModelNotFoundError:
                continue
            except httpx.TimeoutException as exc:
                raise PlanningTimeoutError(
                    "Gemini API request timed out", context={"model": model}
                ) from exc
            except (_TransientUpstreamError, httpx.HTTPError) as exc:
                raise UpstreamUnavailableError(
                    "Gemini API request failed", context={"model": model}
                ) from exc

        raise UpstreamUnavailableError(
            "No configured Gemini model endpoint was available",
            context={"models": list(self._candidate_models())},
        )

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
        if self._external_client is not None:
            response = await self._external_client.post(
                url, headers=headers, json=payload, timeout=GEMINI_TIMEOUT
            )
        else:
            async with httpx.AsyncClient(timeout=GEMINI_TIMEOUT) as client:
                response = await client.post(url, headers=headers, json=payload)

        if response.status_code == 404:
            raise _ModelNotFoundError(f"Gemini model returned HTTP 404: {url}")
        if response.status_code in RETRYABLE_STATUS_CODES:
            raise _TransientUpstreamError(f"Transient HTTP {response.status_code}")
        if response.status_code >= 400:
            raise UpstreamUnavailableError(
                f"Gemini API returned HTTP {response.status_code}"
            )
        return cast(dict[str, Any], response.json())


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


def _parse_work_artifact(raw: dict[str, Any]) -> WorkArtifact:
    """Convert untyped JSON dict into a typed WorkArtifact."""
    schedule = tuple(
        ScheduleItem(
            start_time=str(item.get("start_time", "09:00")),
            end_time=str(item.get("end_time", "10:00")),
            title=str(item.get("title", "Session")),
            owner=str(item.get("owner", "Coordinator")),
            notes=str(item.get("notes", "")),
        )
        for item in _as_list(raw.get("schedule"))
    )
    budget = tuple(
        BudgetItem(
            category=str(item.get("category", "General")),
            allocated_amount=_to_float(item.get("allocated_amount", 0.0)),
            rationale=str(item.get("rationale", "")),
        )
        for item in _as_list(raw.get("budget"))
    )
    checklist = tuple(
        ChecklistItem(
            task=str(item.get("task", "Prepare item")),
            due_timing=str(item.get("due_timing", "1 week before")),
            priority=_normalize_priority(item.get("priority")),
        )
        for item in _as_list(raw.get("checklist"))
    )
    return WorkArtifact(schedule=schedule, budget=budget, checklist=checklist)


def _as_list(value: object) -> list[dict[str, Any]]:
    """Safely coerce a JSON field into a list of dicts."""
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _to_float(value: object) -> float:
    """Safely convert numeric JSON value to float."""
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value)
        except ValueError:
            return 0.0
    return 0.0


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


class SimulatedLlmGateway:
    """Deterministic fallback gateway when no GEMINI_API_KEY is configured."""

    async def run_mastermind(self, brief: EventBrief) -> TaskAssignment:
        """Return a structured decomposition for demo mode."""
        return TaskAssignment(
            strategy_summary=(
                f"Plan {brief.event_type} for {brief.guest_count} guests within "
                f"{brief.total_budget:.0f} {brief.currency} with buffer & contingency."
            ),
            steps=(
                AssignedStep(
                    "S1", "Design non-overlapping schedule", "Include setup & buffers"
                ),
                AssignedStep(
                    "S2",
                    "Allocate budget across venue, food, AV, and contingency",
                    f"Total <= {brief.total_budget:.0f}",
                ),
                AssignedStep(
                    "S3", "Create prioritized preparation checklist", "Cover risks"
                ),
            ),
        )

    async def run_workhorse_draft(
        self, brief: EventBrief, assignment: TaskAssignment
    ) -> WorkArtifact:
        """Produce an initial draft (intentionally includes 1 buffer/budget check)."""
        del assignment
        return WorkArtifact(
            schedule=(
                ScheduleItem("09:00", "10:00", "Venue Setup & AV Check", "Ops Lead"),
                ScheduleItem(
                    "10:00", "12:00", f"{brief.event_type} Main Session", "Host"
                ),
                ScheduleItem("12:00", "13:00", "Refreshments & Networking", "Catering"),
            ),
            budget=(
                BudgetItem(
                    "Venue & Seating", round(brief.total_budget * 0.35, 2), "Hall"
                ),
                BudgetItem(
                    "Food & Drinks", round(brief.total_budget * 0.40, 2), "Guests"
                ),
                BudgetItem(
                    "AV & Supplies", round(brief.total_budget * 0.15, 2), "Audio"
                ),
                BudgetItem(
                    "Contingency", round(brief.total_budget * 0.10, 2), "Buffer"
                ),
            ),
            checklist=(
                ChecklistItem(
                    "Confirm venue booking & power backup", "2 weeks before", "high"
                ),
                ChecklistItem("Finalize catering headcount", "3 days before", "high"),
                ChecklistItem(
                    "Test mic, projector, and check-in desk", "1 day before", "medium"
                ),
            ),
        )

    async def run_workhorse_revise(
        self,
        brief: EventBrief,
        previous_artifact: WorkArtifact,
        issues: tuple[CritiqueIssue, ...],
    ) -> WorkArtifact:
        """Return the revised artifact."""
        del brief, issues
        return previous_artifact

    async def run_devils_advocate(
        self,
        brief: EventBrief,
        artifact: WorkArtifact,
        deterministic_issues: tuple[CritiqueIssue, ...],
    ) -> CritiqueReport:
        """Approve if deterministic checks pass; otherwise flag them."""
        del brief, artifact
        if deterministic_issues:
            return CritiqueReport(
                is_approved=False,
                summary="Deterministic checks found issues to fix.",
                issues=deterministic_issues,
            )
        return CritiqueReport(
            is_approved=True,
            summary=(
                "Schedule has no clashes, budget fits within limit, "
                "and checklist is ready."
            ),
            issues=(),
        )
