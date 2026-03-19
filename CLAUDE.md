# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

AgentForge is an AI Agent orchestration SaaS platform. Monorepo with a FastAPI (Python) backend and Next.js (TypeScript) frontend.

## Build & Run Commands

### Backend
```bash
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload --port 8000       # Dev server
.venv/bin/python -m pytest tests/ -v             # Run all tests
.venv/bin/python -m pytest tests/test_api.py::test_health -v  # Single test
```

### Frontend
```bash
cd frontend
npm run dev          # Dev server (port 3000)
npm run build        # Production build
npm run lint         # Lint
```

### Full Stack (Docker)
```bash
docker compose up -d           # Start all services
docker compose down            # Stop
docker compose logs backend    # View logs
```

## Architecture

### Backend (FastAPI + SQLAlchemy async)
- **`app/main.py`** — App factory, CORS, router registration, DB table creation on startup
- **`app/core/`** — Config (pydantic-settings), database engine/session, security (JWT, password hashing)
- **`app/models/`** — SQLAlchemy ORM: User, Workspace, WorkspaceMember, Agent, AgentRun, ApiKey
- **`app/schemas/`** — Pydantic request/response models (separate from ORM models)
- **`app/api/`** — Route handlers. `deps.py` has auth dependency (`get_current_user`)
- **`app/services/agent_executor.py`** — Core execution engine. Routes to OpenAI/Anthropic/demo based on agent's model field. Background execution via `asyncio.create_task`

### Frontend (Next.js 14 App Router)
- **`src/lib/api.ts`** — Typed API client with auth header injection. All backend calls go through this
- **`src/app/`** — Pages: root redirect, `/login`, `/dashboard` (agent list), `/dashboard/agents/[id]` (detail + runs)
- **`src/components/Sidebar.tsx`** — Navigation sidebar for dashboard layout

### Key Patterns
- All API routes are workspace-scoped: `/workspaces/{workspace_id}/agents/...`
- Auth: JWT Bearer token, stored in localStorage on frontend
- Agent execution: async background task, frontend polls for completion
- Tests use SQLite (aiosqlite) for isolation, overriding DATABASE_URL env var
- Python 3.9 compatibility: use `Optional[X]` and `List[X]` from `typing`, not `X | None` or `list[X]`

### Database
SQLAlchemy async with auto-create tables on startup (no Alembic migrations yet). Models: users → workspaces (via workspace_members) → agents → agent_runs.
