"""Unit tests for deterministic domain validators."""

from dataclasses import replace

import pytest
from hypothesis import given
from hypothesis import strategies as st

from app.domain.errors import ValidationFailedError
from app.domain.models import (
    BudgetItem,
    ChecklistItem,
    EventBrief,
    ScheduleItem,
    WorkArtifact,
)
from app.domain.validators import (
    parse_clock_minutes,
    validate_event_brief,
    validate_work_artifact,
)


def _sample_brief() -> EventBrief:
    return EventBrief(
        event_type="College Tech Fest",
        event_date="2026-12-20",
        total_budget=50000.0,
        guest_count=200,
        currency="INR",
    )


def test_should_accept_valid_event_brief() -> None:
    validate_event_brief(_sample_brief())


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("event_type", "   "),
        ("total_budget", 0.0),
        ("total_budget", -100.0),
        ("guest_count", 0),
        ("guest_count", -5),
        ("event_date", "20-12-2026"),
    ],
)
def test_should_reject_invalid_event_brief(field: str, value: object) -> None:
    brief = _sample_brief()
    invalid = replace(brief, **{field: value})  # type: ignore[arg-type]
    with pytest.raises(ValidationFailedError):
        validate_event_brief(invalid)


def test_should_detect_budget_overrun_and_schedule_clash() -> None:
    brief = _sample_brief()
    artifact = WorkArtifact(
        schedule=(
            ScheduleItem("09:00", "11:00", "Opening Keynote", "Host"),
            ScheduleItem("10:30", "12:00", "Workshop A", "Mentor"),
        ),
        budget=(
            BudgetItem("Venue", 35000.0, "Auditorium"),
            BudgetItem("Food", 25000.0, "Lunch"),
        ),
        checklist=(ChecklistItem("Book mics", "1 week before", "high"),),
    )

    issues = validate_work_artifact(brief, artifact)
    categories = {issue.category for issue in issues}

    assert "budget_overrun" in categories
    assert "time_clash" in categories


def test_should_detect_invalid_and_inverted_times() -> None:
    brief = _sample_brief()
    artifact = WorkArtifact(
        schedule=(
            ScheduleItem("25:00", "10:00", "Bad Hour", "Ops"),
            ScheduleItem("14:00", "13:00", "Inverted", "Ops"),
        ),
        budget=(BudgetItem("Venue", 10000.0, "Hall"),),
        checklist=(ChecklistItem("Check power", "1 day before", "high"),),
    )

    issues = validate_work_artifact(brief, artifact)
    categories = {issue.category for issue in issues}

    assert "invalid_time_format" in categories
    assert "inverted_time_range" in categories


def test_should_pass_clean_artifact_with_zero_issues() -> None:
    brief = _sample_brief()
    artifact = WorkArtifact(
        schedule=(
            ScheduleItem("09:00", "10:00", "Check-in", "Ops"),
            ScheduleItem("10:00", "12:00", "Main Session", "Host"),
        ),
        budget=(
            BudgetItem("Venue", 20000.0, "Hall"),
            BudgetItem("Food", 30000.0, "Catering"),
        ),
        checklist=(ChecklistItem("Confirm AV", "2 days before", "high"),),
    )

    assert validate_work_artifact(brief, artifact) == []


@given(hours=st.integers(0, 23), minutes=st.integers(0, 59))
def test_clock_minutes_property_bounds(hours: int, minutes: int) -> None:
    clock = f"{hours:02d}:{minutes:02d}"
    parsed = parse_clock_minutes(clock)
    assert parsed is not None
    assert 0 <= parsed < 24 * 60


def test_should_reject_agent_name_as_schedule_owner_and_verify_budget_sum() -> None:
    from app.domain.validators import is_budget_verified

    brief = _sample_brief()
    bad_artifact = WorkArtifact(
        schedule=(ScheduleItem("09:00", "10:00", "Setup", "WORKHORSE"),),
        budget=(BudgetItem("Venue", 40000.0, "Hall"),),
        checklist=(ChecklistItem("Power", "1 week before", "high"),),
    )
    issues = validate_work_artifact(brief, bad_artifact)
    categories = {issue.category for issue in issues}
    assert "invalid_schedule_owner" in categories
    assert "budget_mismatch" in categories
    assert not is_budget_verified(brief, bad_artifact.budget)

    exact_budget = (
        BudgetItem("Venue", 30000.0, "Hall"),
        BudgetItem("Food", 20000.0, "Catering"),
    )
    assert is_budget_verified(brief, exact_budget)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("event_date", "2020-01-01"),
        ("guest_count", 2_000_000),
        ("total_budget", 200_000_000.0),
    ],
)
def test_should_reject_past_date_and_extreme_bounds(field: str, value: object) -> None:
    brief = _sample_brief()
    invalid = replace(brief, **{field: value})  # type: ignore[arg-type]
    with pytest.raises(ValidationFailedError):
        validate_event_brief(invalid)


def test_should_allow_adjacent_schedule_slots_without_clash() -> None:
    brief = _sample_brief()
    artifact = WorkArtifact(
        schedule=(
            ScheduleItem("09:00", "10:00", "Setup", "Ops Lead"),
            ScheduleItem("10:00", "12:00", "Main Session", "Event Lead"),
        ),
        budget=(BudgetItem("All", 50000.0, "Full allocation"),),
        checklist=(ChecklistItem("Confirm AV", "2 days before", "high"),),
    )
    assert validate_work_artifact(brief, artifact) == []


def test_should_flag_empty_sections_and_negative_budget_item() -> None:
    brief = _sample_brief()
    empty_artifact = WorkArtifact(schedule=(), budget=(), checklist=())
    categories = {i.category for i in validate_work_artifact(brief, empty_artifact)}
    assert {"budget_missing", "schedule_missing", "checklist_missing"} <= categories

    neg_artifact = WorkArtifact(
        schedule=(ScheduleItem("09:00", "10:00", "Setup", "Ops Lead"),),
        budget=(BudgetItem("Venue", -500.0, "Invalid"),),
        checklist=(ChecklistItem("Power", "1 day before", "low"),),
    )
    neg_categories = {i.category for i in validate_work_artifact(brief, neg_artifact)}
    assert "negative_budget" in neg_categories
