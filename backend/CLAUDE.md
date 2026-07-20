# Backend — CLAUDE.md

Instructions for working on the backend of the e-learning project.

## Project Structure

Refer to [docs/backend/project_structure.md](../docs/backend/project_structure.md) to understand the source layout and layer responsibilities (`api`, `core`, `domain`, `services`, `infras`, `shared`). You don't need to re-read it for every change — only when:

- Starting work in this backend for the first time in a session.
- Adding a new file/module and unsure which layer it belongs in.
- A change touches how layers depend on each other (e.g. crossing from `services` into `api`, or adding a new top-level folder).

For small, well-scoped edits inside a file you already understand, skip re-reading it.

## Howto Docs

For specific recurring tasks, check [docs/backend/howto/](../docs/backend/howto/) before implementing:

- [implement_api.md](../docs/backend/howto/implement_api.md) — adding a new API endpoint.
- [raise_exception.md](../docs/backend/howto/raise_exception.md) — raising/handling errors through `exceptions.py`.
- [design_test_cases.md](../docs/backend/howto/design_test_cases.md) — structuring test cases.

## Workflow

- Write the code first, then run type checking to confirm it's clean. Don't write tests up front.
- Don't run the app, hit endpoints manually, or write ad-hoc verification scripts — the user reviews the code themselves.
- After the user reviews and any requested changes are made, they'll ask for tests (integration or unit) as a separate, explicit step — don't add tests preemptively.
