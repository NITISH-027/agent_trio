# SPEC: The Agent Trio (AI Event Planner)

## Goal
Build and deploy a live web app where a user enters an event type, date, budget, and guest count, and three AI agents (**Mastermind**, **Workhorse**, **Devil's Advocate**) collaborate with deterministic verification to produce a practical, checked, ready-to-use **schedule**, **budget split**, and **checklist**.

## Non-Goals
- User authentication, accounts, or multi-tenant database persistence.
- External calendar OAuth integrations or email/SMS sending.
- Microservices or multi-repo splits.

## Architecture & Boundaries
- `app/domain/`: Framework-free dataclasses, `AppError` hierarchy, and deterministic validators (budget sum, schedule time-slot clashes, checklist completeness).
- `app/application/`: `EventTrioOrchestrator` + `LlmGateway` protocol. Bounded revision loop (`MAX_REVISION_ROUNDS = 2`).
- `app/adapters/`: Gemini API `LlmGateway` (`httpx.AsyncClient` with explicit timeouts + `tenacity` bounded retries) and deterministic fallback mode.
- `app/api/`: FastAPI routes (`POST /api/plan`, `POST /api/plan/stream` SSE, `GET /health`), Pydantic DTOs, RFC 9457 `application/problem+json` error handler.
- `frontend/`: React + TypeScript (`--strict`) + Vite + Tailwind SPA with live Agent War Room trace, Schedule/Budget/Checklist views, and Markdown/JSON export.

## Acceptance Tests
1. Valid `EventBrief` (`College Tech Fest`, future date, `50000`, `200` guests) produces a non-empty schedule (no overlapping slots), budget split (`sum <= 50000`), and checklist.
2. Deterministic validator catches an overspent budget (`sum > total_budget`) or overlapping schedule slots and triggers a Devil's Advocate revision round.
3. Invalid inputs (`budget <= 0`, `guest_count <= 0`, empty `event_type`) return HTTP 422; upstream failure returns RFC 9457 `application/problem+json` 503 with `request_id`.
