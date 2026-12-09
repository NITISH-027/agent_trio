"""Strict JSON extraction and domain-model parsing for Gemini responses."""

import json
import math
from typing import Any

from app.domain.errors import UpstreamUnavailableError
from app.domain.models import (
    AssignedStep,
    BudgetItem,
    ChecklistItem,
    CritiqueIssue,
    CritiqueReport,
    IssueSeverity,
    ScheduleItem,
    TaskAssignment,
    TaskPriority,
    WorkArtifact,
)


def extract_gemini_json(body: dict[str, Any]) -> dict[str, Any]:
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


def parse_task_assignment(raw: dict[str, Any]) -> TaskAssignment:
    """Convert raw Mastermind JSON into a TaskAssignment."""
    steps = tuple(
        AssignedStep(
            step_id=str(item.get("step_id", f"S{idx}")),
            objective=str(item.get("objective", "")),
            constraints=str(item.get("constraints", "")),
        )
        for idx, item in enumerate(as_dict_list(raw.get("steps")), start=1)
    )
    return TaskAssignment(
        strategy_summary=str(raw.get("strategy_summary", "Event plan strategy")),
        steps=steps,
    )


def parse_critique_report(raw: dict[str, Any]) -> CritiqueReport:
    """Convert raw Devil's Advocate JSON into a CritiqueReport."""
    issues = tuple(
        _parse_critique_issue(item) for item in as_dict_list(raw.get("issues"))
    )
    return CritiqueReport(
        is_approved=bool(raw.get("is_approved", False)),
        summary=str(raw.get("summary", "Audit completed.")),
        issues=issues,
    )


def parse_work_artifact(raw: dict[str, Any]) -> WorkArtifact:
    """Convert untyped JSON dict into a typed WorkArtifact."""
    return WorkArtifact(
        schedule=_parse_schedule_items(raw.get("schedule")),
        budget=_parse_budget_items(raw.get("budget")),
        checklist=_parse_checklist_items(raw.get("checklist")),
    )


def as_dict_list(value: object) -> list[dict[str, Any]]:
    """Safely coerce a JSON field into a list of dicts."""
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _parse_critique_issue(item: dict[str, Any]) -> CritiqueIssue:
    """Convert an untyped critique issue object into a CritiqueIssue."""
    return CritiqueIssue(
        severity=_normalize_severity(item.get("severity")),
        category=str(item.get("category", "risk")),
        description=str(item.get("description", "Issue detected")),
        fix_instruction=str(item.get("fix_instruction", "Revise draft")),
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
        for item in as_dict_list(raw_items)
    )


def _parse_budget_items(raw_items: object) -> tuple[BudgetItem, ...]:
    """Parse budget items from JSON list."""
    return tuple(
        BudgetItem(
            category=str(item.get("category", "General")),
            allocated_amount=_to_finite_float(item.get("allocated_amount", 0.0)),
            rationale=str(item.get("rationale", "")),
        )
        for item in as_dict_list(raw_items)
    )


def _parse_checklist_items(raw_items: object) -> tuple[ChecklistItem, ...]:
    """Parse checklist items from JSON list."""
    return tuple(
        ChecklistItem(
            task=str(item.get("task", "Prepare item")),
            due_timing=str(item.get("due_timing", "1 week before")),
            priority=_normalize_priority(item.get("priority")),
        )
        for item in as_dict_list(raw_items)
    )


def _to_finite_float(value: object) -> float:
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
