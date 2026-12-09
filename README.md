# 🤖 Agent Trio — AI Event Planner

A multi-agent AI event planner where **Mastermind**, **Workhorse**, and **Devil's Advocate** collaborate to turn a short event brief into a checked schedule, exact budget split, and interactive checklist.

**Live Demo:** `[Replace with your live URL]`

---

## 🎯 Problem Statement

Organising an event means coordinating a clash-free schedule, dividing a fixed budget across categories without overspending, and tracking preparation tasks. A single AI prompt often drafts plausible plans that quietly violate budget totals, overlap time slots, or assign vague responsibilities.

**How this app solves it:** Three specialized AI agents work in sequence with deterministic Python domain validators (`budget_validator`, `schedule_validator`). Flaws caught by either Devil's Advocate or the code validators are sent back to Workhorse for revision before the final plan is shown.

---

## 🔄 How It Works

1. **Mastermind (Strategist):** Breaks the event brief into ordered steps (`TaskAssignment`) covering schedule, budget, and checklist.
2. **Workhorse (Executor):** Produces the initial `WorkArtifact` (schedule, budget split, checklist) and revises drafts using Devil's Advocate's `fix_instruction` items.
3. **Devil's Advocate (Reviewer):** Runs together with deterministic domain checks (`validate_work_artifact`). If blockers exist or `is_approved` is false, work goes back to Workhorse for up to **2 rounds** (`MAX_REVISION_ROUNDS = 2` in `app/application/orchestrator.py`).

```mermaid
flowchart LR
    B["Event Brief"] --> M["1. Mastermind<br/>Breaks brief into steps"]
    M --> W["2. Workhorse<br/>Drafts schedule, budget & checklist"]
    W --> V["Deterministic Validators<br/>Exact budget, HH:MM & overlaps, real owners"]
    V --> D["3. Devil's Advocate<br/>Audits risks & validator findings"]
    D -- "Blockers / changes requested (max 2 rounds)" --> W
    D -- "Approved or round 2 reached" --> P["Final Event Plan + Live Trace"]
```

---

## ✨ Features

- **3-Screen Flow:**
  1. **Event Brief Form:** Presets (`College Fest`, `Workshop`, `Birthday`, `Custom`), Date, Guests, Budget (`INR`, `USD`, `EUR`), and Notes.
  2. **Agent Trio at Work:** Live Server-Sent Events (`/api/plan/stream`) timeline showing `Planning` for Mastermind, Workhorse drafts/revisions, Devil's Advocate risk category pills, and a summary bar.
  3. **Your Plan Is Ready:** Tabbed `Schedule`, `Budget`, and `Checklist` workspace with `Agent Trace` and `Prompts` drawers.
- **Schedule Timeline:** 24-hour `HH:MM` slots with real event team roles (e.g. `Event Lead`, `AV Coordinator`) — AI agent names are rejected by code validation.
- **Budget Split & Exact-Total Check:** SVG donut chart, itemized breakdown with percentages/rationales, and a green **`Budget verified`** badge shown only when allocations are non-negative and sum to `total_budget` within `0.01`.
- **Interactive Checklist:** Starts unticked (`0 of N completed`), lets the user tick tasks with a live green progress bar, and includes due timing and priority (`high`, `medium`, `low`).
- **Export & Transparency:** One-click **Copy as Markdown**, **Download JSON**, and live system prompt inspection via the **Prompts** button (`GET /api/prompts`).

---

## ✅ Problem Requirements Coverage

| Requirement | Implementation in Code |
| :--- | :--- |
| **Input fields** (`event_type`, `date`, `budget`, `guests`) | Validated by `EventBriefRequest` (`app/api/schemas.py`) and `validate_event_brief` (`app/domain/validators.py`), plus optional `currency` & `notes`. |
| **Three agents** | `EventTrioOrchestrator` (`app/application/orchestrator.py`) coordinates `run_mastermind`, `run_workhorse_draft`, `run_workhorse_revise`, and `run_devils_advocate` via `LlmGateway`. |
| **Schedule** | `ScheduleItem` blocks checked for valid `HH:MM`, `start_time < end_time`, non-overlapping ranges, and non-agent owners (`app/domain/schedule_validator.py`). |
| **Budget split** | `BudgetItem` list checked for non-empty, `allocated_amount >= 0`, no overrun, and exact sum within `0.01` (`app/domain/budget_validator.py`). |
| **Checklist** | `ChecklistItem` list checked for non-empty tasks with `due_timing` and `priority` (`high`/`medium`/`low`). |
| **Mistakes caught & fixed** | `_run_review_loop` merges deterministic blockers with Devil's Advocate critique and loops back to Workhorse up to 2 rounds. |

---

## 🛡️ Validation, Error Handling & Security

- **Input & Domain Validation:** Rejects empty event types, past dates (`event_date < today`), `total_budget <= 0` or `> 100_000_000`, and `guest_count <= 0` or `> 1_000_000`.
- **Error & Timeout Handling:** `GeminiLlmGateway` uses `5s` connect / `25s` read timeouts and bounded `tenacity` retries (up to 3 attempts / 35s) on HTTP `429`/`5xx`. Errors map to RFC 9457 `application/problem+json` (`422`, `503`, `504`, `500`) or SSE `event: error` frames.
- **Offline Demo Fallback:** When `GEMINI_API_KEY` is unset, `SimulatedLlmGateway` (`app/adapters/simulated_gateway.py`) runs the same 3-agent loop deterministically and shows a Demo Mode notice in the UI.
- **Security:** `GEMINI_API_KEY` is read strictly on the backend (`Settings` in `app/api/config.py`) and sent via `x-goog-api-key` headers; `/health` exposes only `"gemini"` or `"demo"`. Every HTTP and `problem+json` response sets `x-content-type-options: nosniff`, `x-frame-options: DENY`, and `referrer-policy: strict-origin-when-cross-origin`. `.env` is excluded via `.gitignore`.

---

## 🏗️ Tech Stack & Architecture

- **Backend:** Python 3.12, FastAPI, Pydantic v2, `httpx`, `tenacity`, `structlog`.
- **Frontend:** React 19, TypeScript (`strict: true`), Vite, Tailwind CSS v4, Lucide Icons (built into `app/static/`).
- **Clean Architecture (`import-linter` enforced):**
  - `app/domain/` — Framework-free frozen slotted dataclasses, domain errors, and pure budget/schedule/brief validators.
  - `app/application/` — `LlmGateway` Protocol port and `EventTrioOrchestrator`.
  - `app/adapters/` — `GeminiLlmGateway`, `gemini_parser`, `SimulatedLlmGateway`, and system prompts.
  - `app/api/` — FastAPI routes, DTO schemas, RFC 9457 handlers, and structured request logging.
  - `app/main.py` — Composition root and static SPA mount.
- **Why Gemini & Model Fallback:** Uses `gemini-flash-lite-latest` (`temperature: 0.3`, `responseMimeType: "application/json"`) for low-latency (`~1.4s`) structured JSON generation across multi-agent turns. If a model alias returns HTTP `404`, `GeminiLlmGateway` falls back across `gemini-flash-lite-latest` → `gemini-3.1-flash-lite` → `gemini-2.5-flash-lite` → `gemini-flash-latest`.

---

## 🧪 Code Quality & Testing

| Check | Command | Latest Verified Result |
| :--- | :--- | :--- |
| **Backend tests & coverage** | `uv run pytest -q` | **41 passed**, **95.88%** branch coverage (unit, integration, Hypothesis, Schemathesis) |
| **Lint & format** | `uv run ruff check . && uv run ruff format --check .` | **0 issues** (`33` files formatted) |
| **Strict typing** | `uv run mypy app` | **0 issues** (`23` files, `strict = true`) |
| **Architecture boundaries** | `uv run lint-imports` | **3 kept, 0 broken** |
| **Dependencies & dead code** | `uv run deptry . && uv run vulture app --min-confidence 100` | **0 issues** |
| **Cyclomatic complexity** | `uv run radon cc app -s -n C` | **0 functions** above CC 10 |
| **Frontend tests, lint & build** | `cd frontend && npm run lint && npm test && npm run build` | **0 ESLint warnings**, **4 passed** (Vitest + RTL), clean Vite build |
| **Lighthouse (local `127.0.0.1`)** | `npx lighthouse ... --only-categories=accessibility,performance` | **Accessibility: 100**, **Performance: 100** |

---

## ♿ Accessibility (WCAG 2.1 AA)

- Semantic `<main>` landmark, `<fieldset>`/`<legend>`, `aria-pressed` preset pills, and `role="alert"` error banners on the form.
- `aria-live="polite"` agent trace region and `role="status"` loading row for screen-reader progress announcements.
- Accessible `role="tablist"`/`role="tab"`/`aria-selected`/`role="tabpanel"` navigation, `role="checkbox"`/`aria-checked` checklist items, and `role="img"` + `aria-label` on the SVG budget chart.
- `:focus-visible` keyboard outlines, `@media (prefers-reduced-motion: reduce)` support, and `>= 4.5:1` text/pill contrast.

---

## 💻 Run Locally

### Prerequisites
- Python 3.12+ with [`uv`](https://docs.astral.sh/uv/)
- Node.js 20+ with `npm`

### Steps
```powershell
cp .env.example .env
# Optional: set GEMINI_API_KEY=<your_key> inside .env (leave empty for Demo Mode)
uv sync
cd frontend; npm install; npm run build; cd ..
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000
```
Open `http://127.0.0.1:8000` in your browser.

---

## ⚠️ Assumptions & Limitations

- **Single-day schedule:** `parse_clock_minutes` validates `00:00`–`23:59` (`start_time < end_time`), so multi-day or past-midnight events are not modeled.
- **Revision cap:** `MAX_REVISION_ROUNDS = 2` limits retries to keep latency bounded; if an LLM still fails a check on round 2, the plan returns with a `Reviewed (2 rounds)` badge instead of `Checked and approved`.
- **In-memory state:** No database is used; generated plans and checklist ticks exist only in browser memory until copied or downloaded.
- **Static prompt catalog:** `app.state.prompt_catalog` is loaded once at startup.

---

## 👤 Author

Built solo by **Nitish Prabagaran** (`NITISH-027`). Every system and engineering prompt used is documented in [PROMPTS.md](PROMPTS.md).
