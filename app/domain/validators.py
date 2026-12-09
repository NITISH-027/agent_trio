"""Deterministic domain validators for event briefs and generated plans."""

from datetime import date

from app.domain.budget_validator import (
    MAX_BUDGET_TOLERANCE,
    MAX_TOTAL_BUDGET,
    is_budget_verified,
    validate_budget,
)
from app.domain.errors import ValidationFailedError
from app.domain.models import CritiqueIssue, EventBrief, WorkArtifact
from app.domain.schedule_validator import parse_clock_minutes, validate_schedule

__all__ = [
    "MAX_BUDGET_TOLERANCE",
    "MAX_GUEST_COUNT",
    "MAX_TOTAL_BUDGET",
    "is_budget_verified",
    "parse_clock_minutes",
    "validate_budget",
    "validate_event_brief",
    "validate_schedule",
    "validate_work_artifact",
]

MAX_GUEST_COUNT = 1_000_000


def validate_event_brief(brief: EventBrief) -> None:
    """Validate user-supplied EventBrief invariants."""
    if not brief.event_type.strip():
        raise ValidationFailedError("event_type must not be empty")
    if brief.total_budget <= 0 or brief.total_budget > MAX_TOTAL_BUDGET:
        raise ValidationFailedError(
            "total_budget must be between 0 and 100,000,000",
            context={"total_budget": brief.total_budget},
        )
    if brief.guest_count <= 0 or brief.guest_count > MAX_GUEST_COUNT:
        raise ValidationFailedError(
            "guest_count must be between 1 and 1,000,000",
            context={"guest_count": brief.guest_count},
        )
    _parse_iso_date(brief.event_date)


def _parse_iso_date(raw_date: str) -> date:
    """Parse an ISO YYYY-MM-DD date string and reject past dates."""
    try:
        parsed = date.fromisoformat(raw_date.strip())
    except ValueError as exc:
        raise ValidationFailedError(
            "event_date must be a valid YYYY-MM-DD date",
            context={"event_date": raw_date},
        ) from exc
    if parsed < date.today():
        raise ValidationFailedError(
            "event_date cannot be in the past",
            context={"event_date": raw_date},
        )
    return parsed


def validate_work_artifact(
    brief: EventBrief, artifact: WorkArtifact
) -> list[CritiqueIssue]:
    """Run all deterministic domain checks on a WorkArtifact."""
    issues: list[CritiqueIssue] = []
    issues.extend(validate_budget(brief, artifact.budget))
    issues.extend(validate_schedule(artifact.schedule))
    if not artifact.checklist:
        issues.append(
            CritiqueIssue(
                severity="blocker",
                category="checklist_missing",
                description="Preparation checklist is empty.",
                fix_instruction="Include prioritized preparation tasks.",
            )
        )
    return issues
