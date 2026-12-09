"""Deterministic domain validators for event briefs and generated plans."""

from datetime import date

from app.domain.errors import ValidationFailedError
from app.domain.models import (
    BudgetItem,
    CritiqueIssue,
    EventBrief,
    ScheduleItem,
    WorkArtifact,
)

MINUTES_PER_HOUR = 60
HOURS_PER_DAY = 24
TIME_PARTS_COUNT = 2
MAX_BUDGET_TOLERANCE = 0.01
AGENT_ROLE_NAMES = frozenset(
    {
        "mastermind",
        "workhorse",
        "devils advocate",
        "devil's advocate",
        "system",
        "ai",
        "agent",
    }
)


def is_budget_verified(brief: EventBrief, budget: tuple[BudgetItem, ...]) -> bool:
    """Return True when budget items are non-negative and sum to total_budget."""
    if not budget or any(item.allocated_amount < 0 for item in budget):
        return False
    total_spent = sum(item.allocated_amount for item in budget)
    return abs(total_spent - brief.total_budget) <= MAX_BUDGET_TOLERANCE


def validate_event_brief(brief: EventBrief) -> None:
    """Validate user-supplied EventBrief invariants.

    Args:
        brief: The event parameters to validate.

    Raises:
        ValidationFailedError: If any required invariant is violated.
    """
    if not brief.event_type.strip():
        raise ValidationFailedError("event_type must not be empty")
    if brief.total_budget <= 0:
        raise ValidationFailedError(
            "total_budget must be greater than zero",
            context={"total_budget": brief.total_budget},
        )
    if brief.guest_count <= 0:
        raise ValidationFailedError(
            "guest_count must be greater than zero",
            context={"guest_count": brief.guest_count},
        )
    _parse_iso_date(brief.event_date)


def _parse_iso_date(raw_date: str) -> date:
    """Parse an ISO YYYY-MM-DD date string."""
    try:
        return date.fromisoformat(raw_date.strip())
    except ValueError as exc:
        raise ValidationFailedError(
            "event_date must be a valid YYYY-MM-DD date",
            context={"event_date": raw_date},
        ) from exc


def parse_clock_minutes(clock_str: str) -> int | None:
    """Convert HH:MM (24-hour) into minutes since midnight, or None if invalid."""
    parts = clock_str.strip().split(":")
    if len(parts) != TIME_PARTS_COUNT:
        return None
    try:
        hours = int(parts[0])
        minutes = int(parts[1])
    except ValueError:
        return None
    if not (0 <= hours < HOURS_PER_DAY and 0 <= minutes < MINUTES_PER_HOUR):
        return None
    return hours * MINUTES_PER_HOUR + minutes


def validate_budget(
    brief: EventBrief, budget: tuple[BudgetItem, ...]
) -> list[CritiqueIssue]:
    """Check budget allocations for negative values or total budget overrun."""
    if not budget:
        return [
            CritiqueIssue(
                severity="blocker",
                category="budget_missing",
                description="Budget split is empty.",
                fix_instruction="Provide an itemized budget split.",
            )
        ]

    issues: list[CritiqueIssue] = []
    for item in budget:
        if item.allocated_amount < 0:
            issues.append(
                CritiqueIssue(
                    severity="blocker",
                    category="negative_budget",
                    description=(
                        f"Category '{item.category}' has negative amount "
                        f"{item.allocated_amount}."
                    ),
                    fix_instruction=f"Set '{item.category}' amount >= 0.",
                )
            )

    total_spent = sum(item.allocated_amount for item in budget)
    if total_spent > brief.total_budget + MAX_BUDGET_TOLERANCE:
        overrun = round(total_spent - brief.total_budget, 2)
        issues.append(
            CritiqueIssue(
                severity="blocker",
                category="budget_overrun",
                description=(
                    f"Allocated total {total_spent:.2f} {brief.currency} exceeds "
                    f"budget {brief.total_budget:.2f} by {overrun:.2f}."
                ),
                fix_instruction=(
                    f"Reduce allocations by at least {overrun:.2f} {brief.currency} "
                    "so total equals total_budget."
                ),
            )
        )
    elif abs(total_spent - brief.total_budget) > MAX_BUDGET_TOLERANCE:
        diff = round(brief.total_budget - total_spent, 2)
        issues.append(
            CritiqueIssue(
                severity="blocker",
                category="budget_mismatch",
                description=(
                    f"Allocated total {total_spent:.2f} {brief.currency} differs "
                    f"from budget {brief.total_budget:.2f} by {diff:.2f}."
                ),
                fix_instruction=(
                    f"Reallocate categories so the budget split sums exactly to "
                    f"{brief.total_budget:.2f} {brief.currency}."
                ),
            )
        )
    return issues


def validate_schedule(schedule: tuple[ScheduleItem, ...]) -> list[CritiqueIssue]:
    """Check schedule items for invalid times, inverted ranges, and overlaps."""
    if not schedule:
        return [
            CritiqueIssue(
                severity="blocker",
                category="schedule_missing",
                description="Event schedule is empty.",
                fix_instruction="Add a chronological HH:MM schedule for the event.",
            )
        ]

    parsed_slots: list[tuple[int, int, ScheduleItem]] = []
    issues: list[CritiqueIssue] = []

    for item in schedule:
        owner_norm = item.owner.strip().lower().replace("_", " ")
        if not owner_norm or owner_norm in AGENT_ROLE_NAMES:
            issues.append(
                CritiqueIssue(
                    severity="blocker",
                    category="invalid_schedule_owner",
                    description=(
                        f"'{item.title}' uses invalid owner '{item.owner}'; "
                        "agent names are not allowed."
                    ),
                    fix_instruction=(
                        "Assign a real event team role (e.g., 'Event Lead', "
                        "'AV Team', 'Registration Desk')."
                    ),
                )
            )
        start_min = parse_clock_minutes(item.start_time)
        end_min = parse_clock_minutes(item.end_time)
        if start_min is None or end_min is None:
            issues.append(
                CritiqueIssue(
                    severity="blocker",
                    category="invalid_time_format",
                    description=(
                        f"'{item.title}' has invalid HH:MM time "
                        f"({item.start_time}-{item.end_time})."
                    ),
                    fix_instruction="Use 24-hour HH:MM for start_time and end_time.",
                )
            )
            continue
        if start_min >= end_min:
            issues.append(
                CritiqueIssue(
                    severity="blocker",
                    category="inverted_time_range",
                    description=(
                        f"'{item.title}' ends at {item.end_time} "
                        f"before/at start {item.start_time}."
                    ),
                    fix_instruction=f"Adjust '{item.title}' so start_time < end_time.",
                )
            )
            continue
        parsed_slots.append((start_min, end_min, item))

    issues.extend(_find_overlaps(parsed_slots))
    return issues


def _find_overlaps(
    parsed_slots: list[tuple[int, int, ScheduleItem]],
) -> list[CritiqueIssue]:
    """Detect overlapping time windows among valid schedule slots."""
    sorted_slots = sorted(parsed_slots, key=lambda entry: entry[0])
    overlaps: list[CritiqueIssue] = []
    for index in range(1, len(sorted_slots)):
        _prev_start, prev_end, prev_item = sorted_slots[index - 1]
        curr_start, _curr_end, curr_item = sorted_slots[index]
        if curr_start < prev_end:
            overlaps.append(
                CritiqueIssue(
                    severity="blocker",
                    category="time_clash",
                    description=(
                        f"'{curr_item.title}' ({curr_item.start_time}-"
                        f"{curr_item.end_time}) overlaps with '{prev_item.title}' "
                        f"({prev_item.start_time}-{prev_item.end_time})."
                    ),
                    fix_instruction=(
                        f"Reschedule '{curr_item.title}' to start at or after "
                        f"{prev_item.end_time}."
                    ),
                )
            )
    return overlaps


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
