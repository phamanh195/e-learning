# Backend Commands

Command reference for the backend. Look up what you need; see
[project_structure.md](project_structure.md) for source layout,
[howto/design_test_cases.md](howto/design_test_cases.md) for what belongs in each test type, and
[howto/create_command.md](howto/create_command.md) for adding a new CLI command.

All commands run from the repo root; `uv` is pointed at the backend project via
`--directory backend`.

- [Setup](#setup)
- [Run](#run)
- [Lint](#lint)
- [Migrations](#migrations)
- [CLI](#cli)
- [Tests](#tests)

## Setup

```bash
uv sync --directory backend
cp envs/backend.env.example envs/backend.env   # fill in DATABASE_URL, JWT secret, etc.
```

## Run

```bash
# Start Database
docker compose up -d postgres

# API with auto-reload
uv run --directory backend uvicorn app.main:app --reload

# Full stack (postgres, backend, worker, frontend) in containers
docker compose up -d
```

## Lint

```bash
uv run --directory backend ruff check
```

## Migrations

Schema changes are managed with Alembic against your local dev database (`DATABASE_URL` in
`envs/backend.env`), reading `Table` definitions from
[tables.py](../../backend/app/infras/db/tables.py):

```bash
# Apply all pending migrations
uv run --directory backend alembic upgrade head

# Generate a migration from changes made to tables.py
uv run --directory backend alembic revision --autogenerate -m "add foo column"

# Roll back the last migration
uv run --directory backend alembic downgrade -1

# Show current revision / full history
uv run --directory backend alembic current
uv run --directory backend alembic history
```

Autogenerate diffs `tables.py` against the live database, so run `upgrade head` first if the
database isn't already current. Always review the generated migration file under
`alembic/versions/` before applying it. That directory is gitignored — each developer generates
and applies migrations locally rather than committing them.

## CLI

Operator-facing commands, defined in [`backend/cli/`](../../backend/cli):

```bash
# List available commands
uv run --directory backend python -m cli --help

# Create a user (prompts for a password with hidden/confirmed input if --password is omitted)
uv run --directory backend python -m cli create-user <username>

# Import a book's exams from resources/<slug> (metadata.json + tests/*.json) into the database.
# Upserts the book and each test as an exam, keyed by exam_code — safe to re-run.
uv run --directory backend python -m cli import-exams <slug>
uv run --directory backend python -m cli import-exams ets_2026

# Also copy resources/<slug>/images into the static dir (settings.static_dir), skipped by default.
uv run --directory backend python -m cli import-exams ets_2026 --copy-images

# Run the ETS reading extractor agent on a PDF, writing output to resources/<book_slug>/
# (metadata.json, exams/*.json, images/, a copy of the source PDF). book_link may be a
# local path or an http(s) URL.
uv run --directory backend python -m cli extract-reading <book_link> <book_name>
uv run --directory backend python -m cli extract-reading ~/Downloads/ets_2026.pdf "ETS 2026"

# Extract only a page range of a NEW source PDF (plus a trailing answers-only slice so
# questions in that range can still be scored). book_name is only needed here, on the
# first run for a book — it's what the book_slug is derived from.
uv run --directory backend python -m cli extract-reading-partial <book_link> <book_name> --start-page <n> --end-page <n>
uv run --directory backend python -m cli extract-reading-partial ~/Downloads/ets_2026.pdf "ETS 2026" --start-page 1 --end-page 40

# Resume an incomplete extraction for an EXISTING book_slug (printed by the commands above):
# (re-)extract only a page range and merge into resources/<book_slug>/. No book_name — the
# book already exists, so only book_slug is needed.
uv run --directory backend python -m cli resume-extract-reading <book_slug> --start-page <n> --end-page <n>
uv run --directory backend python -m cli resume-extract-reading ets_2026 --start-page 41 --end-page 80

# Delete ALL attempts, exams, and books from the database (prompts for confirmation).
uv run --directory backend python -m cli clean-data

# Skip the confirmation prompt.
uv run --directory backend python -m cli clean-data --force
```

## Tests

Tests need a reachable Postgres — start it once with `docker compose up -d postgres`. The test
suite creates/drops its own database (`toeic_test` by default) automatically; override with
`TEST_DATABASE_URL` if needed.

```bash
# Full suite (integration + unit)
uv run --directory backend pytest

# Integration only — hits the real test DB (api/ and repositories/)
uv run --directory backend pytest tests/integrations

# Unit only — mocked collaborators, no DB (domain/ and services/)
uv run --directory backend pytest tests/unittests

# A single file or test
uv run --directory backend pytest tests/integrations/api/test_exams.py
uv run --directory backend pytest tests/integrations/api/test_exams.py::test_get_exam_returns_200
```
