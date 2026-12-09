"""Application-layer ports (interfaces) for external capabilities."""

from collections.abc import Awaitable, Callable
from typing import Protocol

from app.domain.models import (
    AgentTraceEvent,
    CritiqueIssue,
    CritiqueReport,
    EventBrief,
    TaskAssignment,
    WorkArtifact,
)

TraceCallback = Callable[[AgentTraceEvent], Awaitable[None]]


class LlmGateway(Protocol):
    """Port abstracting the three AI agent roles behind one interface."""

    async def run_mastermind(self, brief: EventBrief) -> TaskAssignment:
        """Break the event brief into ordered steps for Workhorse."""
        ...

    async def run_workhorse_draft(
        self, brief: EventBrief, assignment: TaskAssignment
    ) -> WorkArtifact:
        """Produce the initial schedule, budget split, and checklist."""
        ...

    async def run_workhorse_revise(
        self,
        brief: EventBrief,
        previous_artifact: WorkArtifact,
        issues: tuple[CritiqueIssue, ...],
    ) -> WorkArtifact:
        """Revise the draft to resolve all flagged critique issues."""
        ...

    async def run_devils_advocate(
        self,
        brief: EventBrief,
        artifact: WorkArtifact,
        deterministic_issues: tuple[CritiqueIssue, ...],
    ) -> CritiqueReport:
        """Audit the draft for mistakes, risks, and infeasible items."""
        ...
