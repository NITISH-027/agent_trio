# The Agent Trio — AI Event Planner

> Built for **PromptWars x Syntax Squad** — A collaborative multi-agent AI Event Planner where **Mastermind**, **Workhorse**, and **Devil's Advocate** work as a team to turn an event brief into a practical, verified, ready-to-use **schedule**, **budget split**, and **checklist**.

**Live Demo:** `[Replace with your Render URL after deploy, e.g. https://agent-trio-event-planner.onrender.com]`

---

## How The Agent Trio Works

```mermaid
flowchart LR
    U["User Brief<br/>(type, date, budget, guests)"] --> M["1. Mastermind<br/>Breaks brief into ordered steps"]
    M --> W["2. Workhorse<br/>Drafts schedule, budget & checklist"]
    W --> V["Deterministic Validator<br/>Budget sum, time ordering & overlaps"]
    V --> D["3. Devil's Advocate<br/>Audits risks & domain findings"]
    D -- "Issues found (<= 2 rounds)" --> W
    D -- "Approved / Finalized" --> R["Verified Event Plan<br/>(Schedule, Budget, Checklist + Live War-Room Trace)"]
```

1. **Mastermind** decomposes the event brief into concrete, scoped steps across Schedule, Budget Split, and Checklist.
2. **Workhorse** executes each step (and revises drafts using exact `fix_instruction` items when challenged).
3. **Devil's Advocate** pairs LLM critique with deterministic domain invariants (`validate_work_artifact` checking clock ordering, non-overlapping timeslots, and budget non-overspending) and sends flawed drafts back for revision before returning the final plan.

---

## Key Features

- **3-State Workspace Flow:** Clean Event Brief form → Live **Agent Trio at work** timeline (SSE) → **Your plan is ready** with Schedule, Donut Budget Split + **Budget verified** badge, and interactive Checklist.
- **Practical Outputs:** Tabbed **Schedule**, **Budget**, and **Checklist** (starts unticked and user-tickable) plus **Copy as Markdown** and **Download JSON** export.
- **Prompt Transparency:** Inspect the exact system prompts powering all three agents in the UI (**Prompts** drawer) or via `GET /api/prompts` and [PROMPTS.md](PROMPTS.md).
- **Resilient by Design:** Powered by Google Gemini (`gemini-flash-lite-latest` with automatic fallback) with explicit timeouts, bounded `tenacity` retries, RFC 9457 `application/problem+json` error responses, and a deterministic `SimulatedLlmGateway` fallback when running offline without `GEMINI_API_KEY`.

---

## Google Gemini Integration & Fallback Strategy

- **Primary Model (`gemini-flash-lite-latest`):** Selected for low-latency (`~1.4s` per call), native `responseMimeType: "application/json"` structured output, and free-tier throughput across multi-round agent loops (`Mastermind → Workhorse → Devil's Advocate`).
- **Automatic Model Fallback ([llm_gateway.py](app/adapters/llm_gateway.py)):** If a model alias returns HTTP `404`, `GeminiLlmGateway` automatically falls back across `gemini-flash-lite-latest` → `gemini-3.1-flash-lite` → `gemini-2.5-flash-lite` → `gemini-flash-latest` with bounded `tenacity` retries on `429`/`5xx` and explicit `25s` read timeouts.
- **Deterministic Offline Fallback ([simulated_gateway.py](app/adapters/simulated_gateway.py)):** When `GEMINI_API_KEY` is unset, `SimulatedLlmGateway` runs the same 3-agent loop deterministically and displays a Demo Mode notice in the UI.
- **Server-Side-Only Key Security:** `GEMINI_API_KEY` is read strictly on the backend (`Settings` in [config.py](app/api/config.py)), sent only via server-to-server `x-goog-api-key` headers, excluded from git/Docker (`.gitignore`, `.dockerignore`), and never exposed to the browser (`/health` returns only `"gemini"` or `"demo"`).

---

## Architecture & Tech Stack

- **Backend:** Python 3.12, FastAPI, Pydantic v2, `httpx`, `tenacity`, `structlog` following **Clean Architecture** (`app/domain` -> `app/application` -> `app/adapters` & `app/api`, enforced by `import-linter`).
- **Frontend:** React 19, TypeScript (`strict: true`), Vite, Tailwind CSS v4, Lucide Icons, built into `app/static/` for single-URL deployment.
- **Deployment:** Multi-stage `Dockerfile` + `render.yaml` Blueprint for Render.

---

## Local Development

### Prerequisites
- Python 3.12+ with [`uv`](https://docs.astral.sh/uv/)
- Node.js 20+ with `npm`
- Optional: A Google Gemini API key (`GEMINI_API_KEY`)

### 1. Backend Setup
```bash
cp .env.example .env
# Optional: set GEMINI_API_KEY=your-key inside .env
uv sync
uv run uvicorn app.main:app --reload --port 8000
```

### 2. Frontend Setup (Dev Mode)
```bash
cd frontend
npm install
npm run dev
```
The Vite dev server runs at `http://localhost:5173` and proxies `/api` and `/health` to FastAPI on port `8000`.

### 3. Production Build (Single-URL Monolith)
```bash
cd frontend && npm run build && cd ..
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
```

---

## Quality & Verification Gates

```bash
uv run ruff check . && uv run ruff format --check .
uv run mypy app
uv run lint-imports
uv run deptry .
uv run radon cc app -s -n C
uv run vulture app --min-confidence 100
uv run pytest -q   # includes unit, integration, Hypothesis & Schemathesis contract tests
cd frontend && npm run lint && npm test && npm run build
```

---

## Deploying to Render

1. Push this repository (`https://github.com/NITISH-027/agent_trio.git`) to `main`.
2. In Render, choose **New + -> Blueprint** (or **Web Service -> Docker**), connect `NITISH-027/agent_trio`, and set `GEMINI_API_KEY` in Environment Variables.
3. Render builds the multi-stage [Dockerfile](Dockerfile) and verifies `/health`.
4. Update the **Live Demo** URL at the top of this `README.md` once deployed.
