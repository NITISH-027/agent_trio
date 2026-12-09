"""Orchestration of the Mastermind -> Workhorse <-> Devil's Advocate loop."""

from app.application.ports import LlmGateway, TraceCallback
from app.domain.models import (
    AgentTraceEvent,
    CritiqueIssue,
    CritiqueReport,
    EventBrief,
    EventPlan,
    TaskAssignment,
    WorkArtifact,
)
from app.domain.validators import validate_event_brief, validate_work_artifact

MAX_REVISION_ROUNDS = 2


class EventTrioOrchestrator:
    """Coordinates the three AI agents and deterministic domain validators."""

    def __init__(self, llm_gateway: LlmGateway) -> None:
        """Initialize orchestrator with an LlmGateway implementation."""
        self._llm = llm_gateway

    async def execute(
        self,
        brief: EventBrief,
        on_trace: TraceCallback | None = None,
    ) -> EventPlan:
        """Run the full Agent Trio planning workflow for an EventBrief."""
        validate_event_brief(brief)
        trace_log: list[AgentTraceEvent] = []
        assignment = await self._run_mastermind_phase(brief, trace_log, on_trace)
        draft = await self._run_draft_phase(brief, assignment, trace_log, on_trace)
        artifact, final_critique, rounds = await self._run_review_loop(
            brief, draft, trace_log, on_trace
        )
        return EventPlan(
            brief=brief,
            assignment=assignment,
            artifact=artifact,
            final_critique=final_critique,
            revision_rounds=rounds,
            trace=tuple(trace_log),
        )

    async def _run_mastermind_phase(
        self,
        brief: EventBrief,
        trace_log: list[AgentTraceEvent],
        on_trace: TraceCallback | None,
    ) -> TaskAssignment:
        """Execute Mastermind decomposition and emit trace event."""
        assignment = await self._llm.run_mastermind(brief)
        event = AgentTraceEvent(
            agent="mastermind",
            round_number=0,
            status="completed",
            summary=assignment.strategy_summary,
        )
        await _emit_event(event, trace_log, on_trace)
        return assignment

    async def _run_draft_phase(
        self,
        brief: EventBrief,
        assignment: TaskAssignment,
        trace_log: list[AgentTraceEvent],
        on_trace: TraceCallback | None,
    ) -> WorkArtifact:
        """Execute Workhorse initial draft and emit trace event."""
        artifact = await self._llm.run_workhorse_draft(brief, assignment)
        event = AgentTraceEvent(
            agent="workhorse",
            round_number=1,
            status="drafted",
            summary=_summarize_artifact(artifact),
        )
        await _emit_event(event, trace_log, on_trace)
        return artifact

    async def _run_review_loop(
        self,
        brief: EventBrief,
        artifact: WorkArtifact,
        trace_log: list[AgentTraceEvent],
        on_trace: TraceCallback | None,
    ) -> tuple[WorkArtifact, CritiqueReport, int]:
        """Iterate Devil's Advocate audit and Workhorse revision up to cap."""
        current = artifact
        final_critique = CritiqueReport(is_approved=True, summary="Approved.")
        rounds_used = 0
        for round_num in range(1, MAX_REVISION_ROUNDS + 1):
            rounds_used = round_num
            final_critique = await self._audit_and_emit(
                brief, current, round_num, trace_log, on_trace
            )
            if final_critique.is_approved or round_num == MAX_REVISION_ROUNDS:
                break
            current = await self._revise_and_emit(
                brief, current, final_critique.issues, round_num, trace_log, on_trace
            )
        return current, final_critique, rounds_used

    async def _audit_and_emit(
        self,
        brief: EventBrief,
        artifact: WorkArtifact,
        round_num: int,
        trace_log: list[AgentTraceEvent],
        on_trace: TraceCallback | None,
    ) -> CritiqueReport:
        """Run deterministic + LLM audit and emit trace event."""
        merged = await self._audit_once(brief, artifact)
        status = "approved" if merged.is_approved else "changes_requested"
        event = AgentTraceEvent(
            agent="devils_advocate",
            round_number=round_num,
            status=status,
            summary=merged.summary,
            issues=merged.issues,
        )
        await _emit_event(event, trace_log, on_trace)
        return merged

    async def _revise_and_emit(
        self,
        brief: EventBrief,
        artifact: WorkArtifact,
        issues: tuple[CritiqueIssue, ...],
        round_num: int,
        trace_log: list[AgentTraceEvent],
        on_trace: TraceCallback | None,
    ) -> WorkArtifact:
        """Run Workhorse revision and emit trace event."""
        revised = await self._llm.run_workhorse_revise(brief, artifact, issues)
        event = AgentTraceEvent(
            agent="workhorse",
            round_number=round_num + 1,
            status="revised",
            summary=_summarize_artifact(revised),
        )
        await _emit_event(event, trace_log, on_trace)
        return revised

    async def _audit_once(
        self, brief: EventBrief, artifact: WorkArtifact
    ) -> CritiqueReport:
        """Combine deterministic domain checks with Devil's Advocate LLM audit."""
        deterministic_issues = tuple(validate_work_artifact(brief, artifact))
        llm_critique = await self._llm.run_devils_advocate(
            brief, artifact, deterministic_issues
        )
        all_issues = _deduplicate_issues(deterministic_issues + llm_critique.issues)
        has_blockers = any(issue.severity == "blocker" for issue in all_issues)
        is_approved = llm_critique.is_approved and not has_blockers
        return CritiqueReport(
            is_approved=is_approved,
            summary=llm_critique.summary,
            issues=all_issues,
        )


async def _emit_event(
    event: AgentTraceEvent,
    trace_log: list[AgentTraceEvent],
    on_trace: TraceCallback | None,
) -> None:
    """Record a trace event and notify optional streaming callback."""
    trace_log.append(event)
    if on_trace is not None:
        await on_trace(event)


def _deduplicate_issues(
    issues: tuple[CritiqueIssue, ...],
) -> tuple[CritiqueIssue, ...]:
    """Preserve order while removing duplicate issue descriptions."""
    seen: set[str] = set()
    unique: list[CritiqueIssue] = []
    for issue in issues:
        key = issue.description.strip().lower()
        if key not in seen:
            seen.add(key)
            unique.append(issue)
    return tuple(unique)


def _summarize_artifact(artifact: WorkArtifact) -> str:
    """Create a concise human-readable summary of a WorkArtifact."""
    return (
        f"Drafted {len(artifact.schedule)} schedule blocks, "
        f"{len(artifact.budget)} budget categories, "
        f"and {len(artifact.checklist)} checklist tasks."
    )
