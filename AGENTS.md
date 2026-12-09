# AGENTS.md

## Commands
- Lint: `uv run ruff check . && uv run ruff format --check .`
- Types: `uv run mypy app`
- Boundaries: `uv run lint-imports`
- Tests: `uv run pytest -q`
- Deps: `uv run deptry .`

## Rules
- Follow Clean Architecture: `app/domain` never imports `fastapi`, `pydantic`, `httpx`, `app/adapters`, or `app/api`.
- Keep functions small (< 20 lines, McCabe CC <= 10) and files < 300 LOC.
- Never swallow exceptions, never return `None` on error, never put blocking I/O in `async def`.
- Never weaken or delete tests to make a check pass.
- Never commit secrets or `.env`; keep repo on `main` branch only and < 10 MB.
