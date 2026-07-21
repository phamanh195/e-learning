# Backend Commands

Command reference for the backend. Look up what you need; see
[project_structure.md](project_structure.md) for source layout and
[howto/design_test_cases.md](howto/design_test_cases.md) for what belongs in each test type.

All commands run from `backend/` unless noted otherwise.

- [Setup](#setup)
- [Run](#run)
- [Lint](#lint)
- [Migrations](#migrations)
- [CLI](#cli)
- [Tests](#tests)

## Setup

```bash
cd backend
uv sync
cp ../envs/backend.env.example ../envs/backend.env   # fill in DATABASE_URL, JWT secret, etc.
```

## Run

```bash
# From repo root — start Postgres (and Redis, if used by workers)
docker compose up -d postgres

# API with auto-reload
uv run uvicorn app.main:app --reload

# Full stack (postgres, backend, worker, frontend) in containers, from repo root
docker compose up
```

## Lint

```bash
uv run ruff check
```

## Migrations

Schema changes are managed with Alembic against your local dev database (`DATABASE_URL` in
`envs/backend.env`), reading `Table` definitions from
[tables.py](../../backend/app/infras/db/tables.py):

```bash
# Apply all pending migrations
uv run alembic upgrade head

# Generate a migration from changes made to tables.py
uv run alembic revision --autogenerate -m "add foo column"

# Roll back the last migration
uv run alembic downgrade -1

# Show current revision / full history
uv run alembic current
uv run alembic history
```

Autogenerate diffs `tables.py` against the live database, so run `upgrade head` first if the
database isn't already current. Always review the generated migration file under
`alembic/versions/` before applying it. That directory is gitignored — each developer generates
and applies migrations locally rather than committing them.

## CLI

Operator-facing commands, defined in [`backend/cli/`](../../backend/cli):

```bash
# List available commands
uv run python -m cli --help

# Create a user (prompts for a password with hidden/confirmed input if --password is omitted)
uv run python -m cli create-user <username>
```

## Tests

Tests need a reachable Postgres — start it once with `docker compose up -d postgres`. The test
suite creates/drops its own database (`toeic_test` by default) automatically; override with
`TEST_DATABASE_URL` if needed.

```bash
# Full suite (integration + unit)
uv run pytest

# Integration only — hits the real test DB (api/ and repositories/)
uv run pytest tests/integrations

# Unit only — mocked collaborators, no DB (domain/ and services/)
uv run pytest tests/unittests

# A single file or test
uv run pytest tests/integrations/api/test_exams.py
uv run pytest tests/integrations/api/test_exams.py::test_get_exam_returns_200
```
