# Backend Commands

Quick reference for running the backend, applying schema changes, and running tests. See
[project_structure.md](project_structure.md) for source layout and
[howto/design_test_cases.md](howto/design_test_cases.md) for what belongs in each test type.

## Setup

```bash
cd backend
uv sync
cp ../envs/backend.env.example ../envs/backend.env   # fill in DATABASE_URL, JWT secret, etc.
```

## Run

Start Postgres (and Redis, if used by workers) via docker-compose from the repo root:

```bash
docker compose up -d postgres
```

Then run the API with auto-reload:

```bash
cd backend
uv run uvicorn app.main:app --reload
```

Or run the full stack (postgres, backend, worker, frontend) in containers:

```bash
docker compose up
```

## Migrations

There's no migration tool (Alembic, etc.) yet — the schema is the set of SQLAlchemy Core
`Table` definitions in [tables.py](../../backend/app/infras/db/tables.py), and tests apply it
with `metadata.create_all`/`drop_all` against the test database on every run (see
[conftest.py](../../backend/tests/conftest.py)).

To (re)create the schema against your local dev database (`DATABASE_URL` in
`envs/backend.env`), run this from `backend/`:

```bash
uv run python -c "
from sqlalchemy import create_engine
from app.core.config import settings
from app.infras.db.tables import metadata

engine = create_engine(settings.database_url)
with engine.begin() as conn:
    metadata.create_all(conn)
"
```

This is additive (`create_all` skips tables that already exist). To reset the schema, drop the
tables first with `metadata.drop_all(conn)` before `create_all`, or drop/recreate the database.

When adding or changing a table, edit `tables.py` directly — there's no migration file to
generate.

## Tests

Tests need a reachable Postgres — start it once with `docker compose up -d postgres`. The test
suite creates/drops its own database (`toeic_test` by default) automatically; override with
`TEST_DATABASE_URL` if needed.

Run from `backend/`:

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
