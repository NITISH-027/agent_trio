"""Deterministic demo gateway when no GEMINI_API_KEY is configured."""

from app.domain.models import (
    AssignedStep,
    BudgetItem,
    ChecklistItem,
    CritiqueIssue,
    CritiqueReport,
    EventBrief,
    ScheduleItem,
    TaskAssignment,
    WorkArtifact,
)

_DEMO_BUDGET_SHARES: tuple[tuple[str, float, str], ...] = (
    ("Venue & Seating", 0.35, "Hall"),
    ("Food & Drinks", 0.40, "Guests"),
    ("AV & Supplies", 0.15, "Audio"),
    ("Contingency", 0.10, "Buffer"),
)


class SimulatedLlmGateway:
    """Deterministic fallback gateway when no GEMINI_API_KEY is configured."""

    async def run_mastermind(self, brief: EventBrief) -> TaskAssignment:
        """Return a structured decomposition for demo mode."""
        summary = (
            f"Plan {brief.event_type} for {brief.guest_count} guests within "
            f"{brief.total_budget:.0f} {brief.currency} with buffer & contingency."
        )
        steps = (
            AssignedStep("S1", "Design non-overlapping schedule", "Setup & buffers"),
            AssignedStep(
                "S2", "Allocate budget split", f"Total <= {brief.total_budget:.0f}"
            ),
            AssignedStep("S3", "Create preparation checklist", "Cover key risks"),
        )
        return TaskAssignment(strategy_summary=summary, steps=steps)

    async def run_workhorse_draft(
        self, brief: EventBrief, assignment: TaskAssignment
    ) -> WorkArtifact:
        """Produce a clean deterministic schedule, budget split, and checklist."""
        del assignment
        return WorkArtifact(
            schedule=_demo_schedule(brief.event_type),
            budget=_demo_budget(brief.total_budget),
            checklist=_demo_checklist(),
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


def _demo_schedule(event_type: str) -> tuple[ScheduleItem, ...]:
    """Build a non-overlapping 3-block schedule for demo mode."""
    return (
        ScheduleItem("09:00", "10:00", "Venue Setup & AV Check", "Ops Lead"),
        ScheduleItem("10:00", "12:00", f"{event_type} Main Session", "Host"),
        ScheduleItem("12:00", "13:00", "Refreshments & Networking", "Catering"),
    )


def _demo_budget(total_budget: float) -> tuple[BudgetItem, ...]:
    """Allocate exact shares summing to total_budget."""
    return tuple(
        BudgetItem(name, round(total_budget * share, 2), rationale)
        for name, share, rationale in _DEMO_BUDGET_SHARES
    )


def _demo_checklist() -> tuple[ChecklistItem, ...]:
    """Build a starter preparation checklist."""
    return (
        ChecklistItem("Confirm venue booking & power backup", "2 weeks before", "high"),
        ChecklistItem("Finalize catering headcount", "3 days before", "high"),
        ChecklistItem(
            "Test mic, projector, and check-in desk", "1 day before", "medium"
        ),
    )
