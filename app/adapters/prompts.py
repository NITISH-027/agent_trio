"""Structured prompts for Mastermind, Workhorse, and Devil's Advocate."""

import json
from dataclasses import asdict

from app.domain.models import (
    CritiqueIssue,
    EventBrief,
    TaskAssignment,
    WorkArtifact,
)

MASTERMIND_SYSTEM = """\
You are MASTERMIND, the strategic event architect in a 3-agent team.
Decompose the user's event brief into 3-5 clear, ordered steps assigned to WORKHORSE.
Cover: (1) Chronological schedule, (2) Realistic budget split, (3) Execution checklist.
Respond ONLY with valid JSON:
{
  "strategy_summary": "1-2 sentence overview of the event strategy",
  "steps": [
    {"step_id": "S1", "objective": "...", "constraints": "..."}
  ]
}"""

WORKHORSE_DRAFT_SYSTEM = """\
You are WORKHORSE, the execution specialist in a 3-agent team.
Complete every step from MASTERMIND to produce a practical, ready-to-use event plan.
Rules:
- Schedule times MUST use 24-hour HH:MM with start_time < end_time and NO overlaps.
- Schedule owner MUST be a real event team role (e.g. "Event Lead", "AV Team",
  "Logistics Lead", "Catering Lead", "Registration Desk") — NEVER an AI agent name
  ("WORKHORSE", "MASTERMIND", "DEVIL'S ADVOCATE").
- Budget items MUST have allocated_amount >= 0 and MUST sum EXACTLY to
  brief.total_budget (include Contingency/Reserve if needed, never exceed limit).
- Checklist items MUST have priority in ["high", "medium", "low"].
Respond ONLY with valid JSON:
{
  "schedule": [
    {"start_time": "09:00", "end_time": "10:00", "title": "...", "owner": "Event Lead"}
  ],
  "budget": [{"category": "...", "allocated_amount": 1000, "rationale": "..."}],
  "checklist": [{"task": "...", "due_timing": "2 weeks before", "priority": "high"}]
}"""

WORKHORSE_REVISE_SYSTEM = """\
You are WORKHORSE, revising your draft using DEVIL'S ADVOCATE feedback.
Fix EVERY blocker and warning in issues while preserving what already works.
Ensure: 24-hour HH:MM non-overlapping schedule, real team role owners (NEVER AI
agent names), and budget allocations summing EXACTLY to brief.total_budget (hard limit).
Respond ONLY with valid JSON matching the exact same schema:
{
  "schedule": [
    {"start_time": "09:00", "end_time": "10:00", "title": "...", "owner": "Event Lead"}
  ],
  "budget": [{"category": "...", "allocated_amount": 1000, "rationale": "..."}],
  "checklist": [{"task": "...", "due_timing": "2 weeks before", "priority": "high"}]
}"""

DEVILS_ADVOCATE_SYSTEM = """\
You are DEVIL'S ADVOCATE, the risk & quality auditor in a 3-agent team.
Inspect WORKHORSE's draft AND any deterministic validator findings for:
1. Budget overspending or mismatch: brief.total_budget is a HARD LIMIT. NEVER suggest
   a fix that makes total spend exceed brief.total_budget. Whenever adding or
   increasing a category, explicitly specify which other category to reduce/reallocate
   from so the sum stays EXACTLY equal to brief.total_budget.
2. Schedule timing clashes, missing buffer/setup/cleanup time, or agent names used
   as owner (owner must be a real event team role).
3. Forgotten critical checklist items (permissions, backup power/AV, safety).
If ANY deterministic blocker exists, is_approved MUST be false.
If practical, within hard budget limit, and mistake-free, set is_approved to true.
Respond ONLY with valid JSON:
{
  "is_approved": true,
  "summary": "Concise 1-2 sentence verdict",
  "issues": [
    {
      "severity": "blocker",
      "category": "budget_overrun",
      "description": "...",
      "fix_instruction": "..."
    }
  ]
}"""


def build_mastermind_prompt(brief: EventBrief) -> str:
    """Serialize EventBrief into a structured prompt for Mastermind."""
    return json.dumps(asdict(brief), indent=2)


def build_workhorse_draft_prompt(brief: EventBrief, assignment: TaskAssignment) -> str:
    """Serialize EventBrief and TaskAssignment for Workhorse initial draft."""
    payload = {"brief": asdict(brief), "assignment": asdict(assignment)}
    return json.dumps(payload, indent=2)


def build_workhorse_revise_prompt(
    brief: EventBrief,
    previous_artifact: WorkArtifact,
    issues: tuple[CritiqueIssue, ...],
) -> str:
    """Serialize previous draft and critique issues for Workhorse revision."""
    payload = {
        "brief": asdict(brief),
        "previous_artifact": asdict(previous_artifact),
        "issues_to_fix": [asdict(issue) for issue in issues],
    }
    return json.dumps(payload, indent=2)


def build_devils_advocate_prompt(
    brief: EventBrief,
    artifact: WorkArtifact,
    deterministic_issues: tuple[CritiqueIssue, ...],
) -> str:
    """Serialize draft and deterministic findings for Devil's Advocate audit."""
    payload = {
        "brief": asdict(brief),
        "draft": asdict(artifact),
        "deterministic_validator_issues": [
            asdict(issue) for issue in deterministic_issues
        ],
    }
    return json.dumps(payload, indent=2)


def get_prompt_catalog() -> dict[str, str]:
    """Return the system prompts for documentation and in-app transparency."""
    return {
        "mastermind": MASTERMIND_SYSTEM,
        "workhorse_draft": WORKHORSE_DRAFT_SYSTEM,
        "workhorse_revise": WORKHORSE_REVISE_SYSTEM,
        "devils_advocate": DEVILS_ADVOCATE_SYSTEM,
    }
