"""Framework-free domain entities and value objects."""

from dataclasses import dataclass, field
from typing import Literal

AgentRole = Literal["mastermind", "workhorse", "devils_advocate", "system"]
IssueSeverity = Literal["blocker", "warning"]
TaskPriority = Literal["high", "medium", "low"]


@dataclass(frozen=True, slots=True)
class EventBrief:
    """User-supplied parameters describing the event to plan."""

    event_type: str
    event_date: str
    total_budget: float
    guest_count: int
    currency: str = "INR"
    notes: str = ""


@dataclass(frozen=True, slots=True)
class AssignedStep:
    """Single step decomposed by Mastermind for Workhorse."""

    step_id: str
    objective: str
    constraints: str


@dataclass(frozen=True, slots=True)
class TaskAssignment:
    """Mastermind's decomposition of the event planning task."""

    strategy_summary: str
    steps: tuple[AssignedStep, ...]


@dataclass(frozen=True, slots=True)
class ScheduleItem:
    """Single time-boxed block in the event schedule."""

    start_time: str
    end_time: str
    title: str
    owner: str
    notes: str = ""


@dataclass(frozen=True, slots=True)
class BudgetItem:
    """Single category allocation in the event budget split."""

    category: str
    allocated_amount: float
    rationale: str


@dataclass(frozen=True, slots=True)
class ChecklistItem:
    """Actionable preparation task for the event."""

    task: str
    due_timing: str
    priority: TaskPriority
    is_done: bool = False


@dataclass(frozen=True, slots=True)
class WorkArtifact:
    """Complete draft produced or revised by Workhorse."""

    schedule: tuple[ScheduleItem, ...]
    budget: tuple[BudgetItem, ...]
    checklist: tuple[ChecklistItem, ...]


@dataclass(frozen=True, slots=True)
class CritiqueIssue:
    """Specific mistake, risk, or invariant violation flagged during audit."""

    severity: IssueSeverity
    category: str
    description: str
    fix_instruction: str


@dataclass(frozen=True, slots=True)
class CritiqueReport:
    """Devil's Advocate audit result for a WorkArtifact."""

    is_approved: bool
    summary: str
    issues: tuple[CritiqueIssue, ...] = ()


@dataclass(frozen=True, slots=True)
class AgentTraceEvent:
    """Real-time progress event emitted during the Agent Trio workflow."""

    agent: AgentRole
    round_number: int
    status: str
    summary: str
    issues: tuple[CritiqueIssue, ...] = ()


@dataclass(frozen=True, slots=True)
class EventPlan:
    """Final verified event plan returned to the user."""

    brief: EventBrief
    assignment: TaskAssignment
    artifact: WorkArtifact
    final_critique: CritiqueReport
    revision_rounds: int
    trace: tuple[AgentTraceEvent, ...] = field(default_factory=tuple)
