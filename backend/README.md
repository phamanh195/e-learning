# Backend

FastAPI + SQLAlchemy Core + Pydantic backend for the e-learning (TOEIC) app.

See [docs/backend/project_structure.md](../docs/backend/project_structure.md) for the source
layout and layer responsibilities, [CLAUDE.md](CLAUDE.md) for workflow notes, and
[docs/backend/commands.md](../docs/backend/commands.md) for the full command reference (run,
migrations, tests).

## Setup

```bash
uv sync
cp ../envs/backend.env.example ../envs/backend.env   # fill in DATABASE_URL, JWT secret, etc.
```

## Run

```bash
docker compose up -d postgres   # from repo root
uv run uvicorn app.main:app --reload
```

## Test

```bash
uv run pytest                     # full suite
uv run pytest tests/integrations  # integration only
uv run pytest tests/unittests     # unit only
```

See [docs/backend/commands.md](../docs/backend/commands.md) for migrations and more.
