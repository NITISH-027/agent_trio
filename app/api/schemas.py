"""Pydantic request and response DTOs for the HTTP API."""

from dataclasses import asdict

from pydantic import BaseModel, Field

from app.domain.models import EventBrief, EventPlan
from app.domain.validators import MAX_GUEST_COUNT, MAX_TOTAL_BUDGET


class EventBriefRequest(BaseModel):
    """Input payload for generating an event plan."""

    event_type: str = Field(..., min_length=2, max_length=120)
    event_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    total_budget: float = Field(..., gt=0, le=MAX_TOTAL_BUDGET)
    guest_count: int = Field(..., gt=0, le=MAX_GUEST_COUNT)
    currency: str = Field(default="INR", min_length=1, max_length=10)
    notes: str = Field(default="", max_length=1000)

    def to_domain(self) -> EventBrief:
        """Convert validated HTTP DTO into a domain EventBrief."""
        return EventBrief(
            event_type=self.event_type.strip(),
            event_date=self.event_date.strip(),
            total_budget=self.total_budget,
            guest_count=self.guest_count,
            currency=self.currency.strip().upper(),
            notes=self.notes.strip(),
        )


class AssignedStepDto(BaseModel):
    """Serialized Mastermind step."""

    step_id: str
    objective: str
    constraints: str


class TaskAssignmentDto(BaseModel):
    """Serialized Mastermind decomposition."""

    strategy_summary: str
    steps: list[AssignedStepDto]


class ScheduleItemDto(BaseModel):
    """Serialized schedule block."""

    start_time: str
    end_time: str
    title: str
    owner: str
    notes: str


class BudgetItemDto(BaseModel):
    """Serialized budget category."""

    category: str
    allocated_amount: float
    rationale: str


class ChecklistItemDto(BaseModel):
    """Serialized checklist task."""

    task: str
    due_timing: str
    priority: str
    is_done: bool


class WorkArtifactDto(BaseModel):
    """Serialized Workhorse deliverable."""

    schedule: list[ScheduleItemDto]
    budget: list[BudgetItemDto]
    checklist: list[ChecklistItemDto]


class CritiqueIssueDto(BaseModel):
    """Serialized Devil's Advocate issue."""

    severity: str
    category: str
    description: str
    fix_instruction: str


class CritiqueReportDto(BaseModel):
    """Serialized Devil's Advocate verdict."""

    is_approved: bool
    summary: str
    issues: list[CritiqueIssueDto]


class AgentTraceEventDto(BaseModel):
    """Serialized live trace event."""

    agent: str
    round_number: int
    status: str
    summary: str
    issues: list[CritiqueIssueDto]


class EventPlanResponse(BaseModel):
    """Complete verified event plan response."""

    brief: EventBriefRequest
    assignment: TaskAssignmentDto
    artifact: WorkArtifactDto
    final_critique: CritiqueReportDto
    revision_rounds: int
    trace: list[AgentTraceEventDto]

    @classmethod
    def from_domain(cls, plan: EventPlan) -> "EventPlanResponse":
        """Map domain EventPlan to HTTP response DTO."""
        raw = asdict(plan)
        return cls.model_validate(raw)


class HealthResponse(BaseModel):
    """Health check response."""

    status: str
    mode: str
    version: str = "0.1.0"


class PromptCatalogResponse(BaseModel):
    """System prompts exposed for transparency."""

    prompts: dict[str, str]
