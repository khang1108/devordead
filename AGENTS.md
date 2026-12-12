# Repository Guidelines

## Project Structure & Module Organization

- `frontend/` contains a Vite multipage application: a Three.js landing page at `/` and a React application at `/app/`.
- `frontend/src/features/` groups business screens and API services by feature. Keep shared types, components, styles, and infrastructure in `frontend/src/shared/`; routing belongs in `frontend/src/app/`.
- `backend/app/` contains FastAPI routers, SQLite persistence, authentication, configuration, and the code runner. REST endpoints use `/api/v1`; interview WebSockets use `/ws`.
- `docs/` holds proposals, submission documents, architecture diagrams, and screenshot evidence in `docs/evidence/`.

## Build, Test, and Development Commands

Use Node.js 20+ and Python 3.11+. Run commands from the indicated directory.

- Frontend: `cd frontend && npm ci` installs locked dependencies.
- `npm run dev` starts Vite, normally on port 5173; API requests proxy to port 8000.
- `npm run typecheck` checks strict TypeScript; `npm test` runs Vitest unit tests; `npm run build` checks types and builds into `frontend/dist/`.
- `npm run preview` serves the frontend build locally.
- Backend: from `backend/`, run `uv venv .venv`, then `uv pip install --python .venv/bin/python -e .`.
- `.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload` starts the API. Check `/health` and inspect `/docs` for API contracts.

## Coding Style & Naming Conventions

Use two-space indentation for TypeScript/TSX and four spaces for Python. Name React components in PascalCase, functions in camelCase, and Python functions/modules in snake_case. Follow existing `*.service.ts` and screen-specific CSS patterns. Use configured aliases such as `@shared/*`, shared domain types, and CSS design tokens. Keep TypeScript strict; no formatter or lint script is currently configured.

## Testing Guidelines

Backend tests use pytest (`backend/tests/`): `.venv/bin/pytest -q -m "not docker"` for unit/API tests, `-m docker` for real sandbox isolation tests (requires `sandbox/build-images.sh`). Tests never call the real LLM or Gemini; patch `app.llm` / `app.stt` instead. Frontend unit tests use Vitest + happy-dom (`src/**/*.test.ts[x]`). GitHub Actions (`.github/workflows/ci.yml`) runs all three on every push and PR to `main`. No coverage threshold is configured. For UI changes, still exercise flows against the backend, check responsive layouts, and capture screenshots in `docs/evidence/`.

## Commit & Pull Request Guidelines

Follow history: `feat(backend): ...`, `fix(frontend): ...`, `refactor(frontend): ...`, or `docs: ...`. Keep commits focused. The README workflow uses `frontend` and `backend` branches scoped to their respective directories, merged through PRs. Include purpose, affected flows, verification results, relevant issues, and screenshots for visual changes.

## Security & Configuration

Copy each package's `.env.example` to `.env` before local configuration. Never commit secrets, local databases, or uploaded CVs. Replace the development JWT secret for deployment. Treat code-runner isolation as security-sensitive: subprocess timeouts do not provide container isolation.
