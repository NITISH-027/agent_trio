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
MAX_TOTAL_BUDGET = 100_000_000.0
MAX_GUEST_COUNT = 1_000_000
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


def parse_clock_minutes(clock: str) -> int | None:
    """Convert 24-hour HH:MM string into minutes since midnight, or None."""
    parts = clock.strip().split(":")
    if len(parts) != TIME_PARTS_COUNT:
        return None
    if not (parts[0].isdigit() and parts[1].isdigit()):
        return None
    hours, minutes = int(parts[0]), int(parts[1])
    if not (0 <= hours < HOURS_PER_DAY and 0 <= minutes < MINUTES_PER_HOUR):
        return None
    return hours * MINUTES_PER_HOUR + minutes


def validate_budget(
    brief: EventBrief, budget: tuple[BudgetItem, ...]
) -> list[CritiqueIssue]:
    """Check budget allocations for missing, negative, or mismatched totals."""
    if not budget:
        return [
            CritiqueIssue(
                severity="blocker",
                category="budget_missing",
                description="Budget split is empty.",
                fix_instruction="Provide an itemized budget split.",
            )
        ]
    issues = [
        issue for item in budget if (issue := _validate_budget_item(item)) is not None
    ]
    total_issue = _validate_budget_total(brief, budget)
    if total_issue is not None:
        issues.append(total_issue)
    return issues


def _validate_budget_item(item: BudgetItem) -> CritiqueIssue | None:
    """Validate that a single budget category is non-negative."""
    if item.allocated_amount >= 0:
        return None
    return CritiqueIssue(
        severity="blocker",
        category="negative_budget",
        description=(
            f"Category '{item.category}' has negative amount {item.allocated_amount}."
        ),
        fix_instruction=f"Set '{item.category}' amount >= 0.",
    )


def _validate_budget_total(
    brief: EventBrief, budget: tuple[BudgetItem, ...]
) -> CritiqueIssue | None:
    """Verify total budget matches brief.total_budget within tolerance."""
    if is_budget_verified(brief, budget):
        return None
    total_spent = sum(item.allocated_amount for item in budget)
    if total_spent > brief.total_budget + MAX_BUDGET_TOLERANCE:
        return _budget_overrun_issue(brief, total_spent)
    if abs(total_spent - brief.total_budget) <= MAX_BUDGET_TOLERANCE:
        return None
    return _budget_mismatch_issue(brief, total_spent)


def _budget_overrun_issue(brief: EventBrief, total_spent: float) -> CritiqueIssue:
    """Build blocker issue when allocated budget exceeds brief.total_budget."""
    overrun = round(total_spent - brief.total_budget, 2)
    return CritiqueIssue(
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


def _budget_mismatch_issue(brief: EventBrief, total_spent: float) -> CritiqueIssue:
    """Build blocker issue when allocated budget does not match total_budget."""
    diff = round(brief.total_budget - total_spent, 2)
    return CritiqueIssue(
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


def validate_schedule(schedule: tuple[ScheduleItem, ...]) -> list[CritiqueIssue]:
    """Check schedule items for owners, valid times, inverted ranges, and overlaps."""
    if not schedule:
        return [_missing_schedule_issue()]
    parsed_slots: list[tuple[int, int, ScheduleItem]] = []
    issues: list[CritiqueIssue] = []
    for item in schedule:
        issues.extend(_collect_schedule_item_issues(item, parsed_slots))
    issues.extend(_find_overlaps(parsed_slots))
    return issues


def _missing_schedule_issue() -> CritiqueIssue:
    """Return blocker issue for an empty schedule."""
    return CritiqueIssue(
        severity="blocker",
        category="schedule_missing",
        description="Event schedule is empty.",
        fix_instruction="Add a chronological HH:MM schedule for the event.",
    )


def _collect_schedule_item_issues(
    item: ScheduleItem, parsed_slots: list[tuple[int, int, ScheduleItem]]
) -> list[CritiqueIssue]:
    """Collect owner and time validation issues for one ScheduleItem."""
    item_issues: list[CritiqueIssue] = []
    if (owner_issue := _validate_schedule_owner(item)) is not None:
        item_issues.append(owner_issue)
    slot, time_issue = _parse_schedule_slot(item)
    if time_issue is not None:
        item_issues.append(time_issue)
    elif slot is not None:
        parsed_slots.append(slot)
    return item_issues


def _validate_schedule_owner(item: ScheduleItem) -> CritiqueIssue | None:
    """Reject empty or AI-agent names used as schedule owners."""
    owner_norm = item.owner.strip().lower().replace("_", " ")
    if owner_norm and owner_norm not in AGENT_ROLE_NAMES:
        return None
    return CritiqueIssue(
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


def _parse_schedule_slot(
    item: ScheduleItem,
) -> tuple[tuple[int, int, ScheduleItem] | None, CritiqueIssue | None]:
    """Validate and convert a ScheduleItem's HH:MM times into minute bounds."""
    start_min = parse_clock_minutes(item.start_time)
    end_min = parse_clock_minutes(item.end_time)
    if start_min is None or end_min is None:
        return None, _invalid_time_issue(item)
    if start_min >= end_min:
        return None, _inverted_time_issue(item)
    return (start_min, end_min, item), None


def _invalid_time_issue(item: ScheduleItem) -> CritiqueIssue:
    """Build blocker issue for non-HH:MM start/end time."""
    desc = f"'{item.title}' has invalid HH:MM ({item.start_time}-{item.end_time})."
    return CritiqueIssue(
        severity="blocker",
        category="invalid_time_format",
        description=desc,
        fix_instruction="Use 24-hour HH:MM for start_time and end_time.",
    )


def _inverted_time_issue(item: ScheduleItem) -> CritiqueIssue:
    """Build blocker issue when end_time is at or before start_time."""
    desc = f"'{item.title}' ends at {item.end_time} before/at {item.start_time}."
    return CritiqueIssue(
        severity="blocker",
        category="inverted_time_range",
        description=desc,
        fix_instruction=f"Adjust '{item.title}' so start_time < end_time.",
    )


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
            overlaps.append(_build_overlap_issue(prev_item, curr_item))
    return overlaps


def _build_overlap_issue(
    prev_item: ScheduleItem, curr_item: ScheduleItem
) -> CritiqueIssue:
    """Create a CritiqueIssue describing a time clash between two schedule slots."""
    return CritiqueIssue(
        severity="blocker",
        category="time_clash",
        description=(
            f"'{curr_item.title}' ({curr_item.start_time}-"
            f"{curr_item.end_time}) overlaps with '{prev_item.title}' "
            f"({prev_item.start_time}-{prev_item.end_time})."
        ),
        fix_instruction=(
            f"Reschedule '{curr_item.title}' to start at or after {prev_item.end_time}."
        ),
    )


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
