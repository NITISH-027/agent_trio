# Prompts Used — The Agent Trio (AI Event Planner)

This file documents the structured system prompts and engineering prompts used to design, build, verify, and refine **The Agent Trio**.

---

## 1. Agent Trio System Prompts (`app/adapters/prompts.py`)

### 1.1 Mastermind Prompt (Task Decomposition & Assignment)
- **Role:** Strategic event architect who breaks an `EventBrief` (event type, date, budget, guest count, notes) into clear, ordered, actionable steps assigned to **Workhorse** across three deliverables: Schedule, Budget Split, and Checklist.
- **Output Contract:** Strict JSON matching `{ "strategy_summary": string, "steps": [{ "id": string, "objective": string, "constraints": string }] }`.

### 1.2 Workhorse Prompt (Execution & Revision)
- **Role:** Execution specialist who completes every step from Mastermind—or revises a previous draft using Devil's Advocate's exact `fix_instruction` list—producing a concrete timeline (`HH:MM` 24-hour `start_time` < `end_time`), itemized budget (`allocated_amount >= 0`, `sum <= total_budget`), and prioritized checklist.
- **Output Contract:** Strict JSON matching `{ "schedule": [...], "budget": [...], "checklist": [...] }`.

### 1.3 Devil's Advocate Prompt (Adversarial Audit & Risk Check)
- **Role:** Skeptical auditor who inspects Workhorse's draft *together with* deterministic validator findings (budget math overruns, overlapping time slots, missing essentials) and either approves (`is_approved: true`) or sends work back with actionable `fix_instruction` items.
- **Output Contract:** Strict JSON matching `{ "is_approved": boolean, "summary": string, "issues": [{ "severity": "blocker"|"warning", "category": string, "description": string, "fix_instruction": string }] }`.


---

## 2. Architecture & Engineering Prompts

### 2.1 Combined-Mode Clean Architecture Prompt
> Design a Clean Architecture blueprint for The Agent Trio (AI Event Planner) with strict dependency boundaries (`app/domain` free of FastAPI/Pydantic/httpx, `app/application` orchestrating `Mastermind -> Workhorse -> Devil's Advocate` up to 2 revision rounds via an `LlmGateway` Protocol, `app/adapters` for Gemini HTTP + structured prompts, `app/api` for RFC 9457 errors and SSE streaming, and a React 19 + TypeScript strict War-Room UI).

### 2.2 Deterministic Domain Guardrails Prompt
> Pair LLM critique from Devil's Advocate with pure domain validators (`validate_event_brief`, `validate_budget`, `validate_schedule`, `validate_work_artifact`) so overspending, inverted `HH:MM` slots, and overlapping schedule blocks are always surfaced as concrete blockers before final output.

### 2.3 Quality-Gate & Verification Prompt
> Enforce zero-warning static checks (`ruff`, `mypy --strict`, `import-linter`, `deptry`, `radon cc <= 10`, `eslint --max-warnings=0`, `tsc -b`), Hypothesis property tests on domain validators, integration tests for SSE & RFC 9457 error handling, and Schemathesis OpenAPI contract tests.
