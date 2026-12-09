"""Unit tests for EventTrioOrchestrator revision loop and bounds."""

import asyncio

from app.application.orchestrator import MAX_REVISION_ROUNDS, EventTrioOrchestrator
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


class FlawedThenFixedGateway:
    """Fake LlmGateway that produces a flawed draft first, then fixes it."""

    def __init__(self) -> None:
        self.revise_calls = 0

    async def run_mastermind(self, brief: EventBrief) -> TaskAssignment:
        return TaskAssignment(
            strategy_summary=f"Plan {brief.event_type}",
            steps=(AssignedStep("S1", "Draft schedule & budget", "Stay under budget"),),
        )

    async def run_workhorse_draft(
        self, brief: EventBrief, assignment: TaskAssignment
    ) -> WorkArtifact:
        del brief, assignment
        return WorkArtifact(
            schedule=(
                ScheduleItem("09:00", "11:00", "Opening", "Host"),
                ScheduleItem("10:00", "12:00", "Clash Session", "Lead"),
            ),
            budget=(BudgetItem("All", 999999.0, "Overspent"),),
            checklist=(ChecklistItem("Confirm hall", "1 week before", "high"),),
        )

    async def run_workhorse_revise(
        self,
        brief: EventBrief,
        previous_artifact: WorkArtifact,
        issues: tuple[CritiqueIssue, ...],
    ) -> WorkArtifact:
        del previous_artifact, issues
        self.revise_calls += 1
        return WorkArtifact(
            schedule=(
                ScheduleItem("09:00", "11:00", "Opening", "Host"),
                ScheduleItem("11:00", "12:30", "Fixed Session", "Lead"),
            ),
            budget=(BudgetItem("All", brief.total_budget * 0.9, "Within limit"),),
            checklist=(ChecklistItem("Confirm hall", "1 week before", "high"),),
        )

    async def run_devils_advocate(
        self,
        brief: EventBrief,
        artifact: WorkArtifact,
        deterministic_issues: tuple[CritiqueIssue, ...],
    ) -> CritiqueReport:
        del brief, artifact
        if deterministic_issues:
            return CritiqueReport(
                is_approved=False,
                summary="Found budget overrun and schedule clash.",
                issues=deterministic_issues,
            )
        return CritiqueReport(
            is_approved=True,
            summary="All checks passed after revision.",
            issues=(),
        )


class AlwaysRejectedGateway(FlawedThenFixedGateway):
    """Fake LlmGateway that never fixes issues, testing loop cap."""

    async def run_workhorse_revise(
        self,
        brief: EventBrief,
        previous_artifact: WorkArtifact,
        issues: tuple[CritiqueIssue, ...],
    ) -> WorkArtifact:
        del brief, issues
        self.revise_calls += 1
        return previous_artifact


def test_should_trigger_revision_when_devils_advocate_finds_flaws() -> None:
    gateway = FlawedThenFixedGateway()
    orchestrator = EventTrioOrchestrator(gateway)
    brief = EventBrief("Workshop", "2026-12-25", 20000.0, 50)

    plan = asyncio.run(orchestrator.execute(brief))

    assert gateway.revise_calls == 1
    assert plan.revision_rounds == 2
    assert plan.final_critique.is_approved is True
    assert [e.agent for e in plan.trace] == [
        "mastermind",
        "workhorse",
        "devils_advocate",
        "workhorse",
        "devils_advocate",
    ]


def test_should_cap_revisions_at_max_rounds() -> None:
    gateway = AlwaysRejectedGateway()
    orchestrator = EventTrioOrchestrator(gateway)
    brief = EventBrief("Workshop", "2026-12-25", 20000.0, 50)

    plan = asyncio.run(orchestrator.execute(brief))

    assert plan.revision_rounds == MAX_REVISION_ROUNDS
    assert plan.final_critique.is_approved is False
