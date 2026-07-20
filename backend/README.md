# Backend

FastAPI + SQLAlchemy Core + Pydantic backend for the e-learning (TOEIC) app.

See [docs/backend/project_structure.md](../docs/backend/project_structure.md) for the source
layout and layer responsibilities, and [CLAUDE.md](CLAUDE.md) for workflow notes.

## Setup

```bash
uv sync
cp .env.example .env   # fill in DATABASE_URL, JWT secret, etc.
```

## Run

```bash
uv run uvicorn app.main:app --reload
```

## Test

```bash
uv run pytest
```
