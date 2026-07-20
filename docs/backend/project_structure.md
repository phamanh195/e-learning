# Backend Project Structure

Backend stack: **FastAPI** (HTTP layer) + **SQLAlchemy Core** (table definitions and query
building — no ORM, no query builder abstraction beyond Core; rows are converted into
**DTOs (`dataclass`)** by hand at the data-access boundary).

This structure is the concrete implementation of the layers described in
[system_architecture.md](../system_architecture.md).

## Source Structure

```
backend/
├── app/
│   ├── api/
│   │   ├── routers/            # router registration/wiring (top-level APIRouter, include_router calls)
│   │   └── v1/                 # current API version (v2/, v3/, ... added later as the API evolves,
│   │       ├── exams.py        # each version folder mirrors this same shape)
│   │       ├── attempts.py     # HTTP endpoints for exams/attempts/auth (path/query parsing, calls services)
│   │       └── auth.py
│   │
│   ├── core/
│   │   ├── config.py           # settings (env vars, DB URL, storage path, secrets)
│   │   ├── middleware.py       # request logging, error handling, CORS
│   │   ├── security.py         # password hashing, JWT/session token encode-decode
│   │   ├── dependencies.py     # FastAPI `Depends` providers (db session, current_user, etc.)
│   │   └── exception_handlers.py  # `@app.exception_handler` registrations — catch `exceptions.*`
│   │                               # (and unhandled errors), map to `shared.schemas.base.ErrorResponse`
│   │
│   ├── exceptions.py           # AppException base + common subclasses: ValidationError,
│   │                            # NotFoundError, UnauthorizedError, ConflictError
│   │
│   ├── domain/
│   │   ├── constants/          # fixed values (e.g. default page size, token TTL)
│   │   ├── enums/               # enums (e.g. ExamPart, AttemptStatus)
│   │   ├── models/               # DTOs (dataclass): Exam, Attempt, User, Question — plain data, no I/O
│   │   ├── value_objects/       # Protocols describing just the fields a rule function needs,
│   │   │                        # not a full DTO (see "value_objects" explanation below)
│   │   └── rules/                # pure business logic/validation (e.g. scoring rules, attempt
│   │                              # state transitions) — takes/returns DTOs or value_objects, no DB or HTTP
│   │
│   ├── services/
│   │   ├── exam_service.py      # orchestrates domain rules + repositories for exam use cases
│   │   ├── attempt_service.py   # orchestrates attempt use cases
│   │   └── auth_service.py      # orchestrates auth use cases
│   │
│   ├── infras/
│   │   ├── db/
│   │   │   ├── tables.py         # SQLAlchemy Core `Table` definitions (schema)
│   │   │   ├── engine.py         # engine/session/connection setup
│   │   │   ├── exam_repository.py     # SQL via Core, rows -> domain DTOs (dataclass)
│   │   │   ├── user_repository.py
│   │   │   └── attempt_repository.py
│   │   └── storage/
│   │       └── file_storage.py   # local filesystem read/write (implements a utils-facing interface)
│   │
│   └── shared/
│       ├── utils/                # generic helpers (pagination, datetime, id generation)
│       ├── messages.py            # user-facing message strings/format templates used in error
│       │                          # responses (no error codes or exception logic)
│       └── schemas/
│           ├── base.py            # common request/response shapes: `ErrorResponse`, pagination
│           │                      # envelope, etc. — reused across every router
│           ├── exam.py
│           ├── attempt.py
│           └── auth.py            # Pydantic request/response models (API input/output only —
│                                   # never used inside domain/services)
│
├── tests/                   # test suite, mirrors app/ package layout
└── pyproject.toml           # dependencies, tooling config
```

## Layer Architecture

| Layer      | Responsibility                                                                 | Depends on            |
|------------|----------------------------------------------------------------------------------|------------------------|
| `api`      | Parse HTTP request → `shared.schemas`, call a service, map result back to a schema response | `services`, `shared.schemas`, `core.dependencies` |
| `core`     | Cross-cutting app plumbing: config, security, middleware, DI wiring, exception handler registration | `exceptions`, `shared.schemas.base` |
| `exceptions` | `AppException` + common subclasses (`ValidationError`, `NotFoundError`, `UnauthorizedError`, `ConflictError`) raised by `domain`/`services` to signal a business-logic failure | — |
| `domain`   | DTOs (`models`), `enums`, `constants`, and business logic (`rules`) — `rules` functions accept either a full DTO or a narrower `value_objects` protocol, whichever fits | nothing outside `domain`, may raise `exceptions` |
| `services` | Orchestrate one use case: fetch DTOs from repositories, pass them (or a subset) into `rules`, return the resulting DTO | `domain`, `infras` repositories, may raise `exceptions` |
| `infras`   | Concrete implementations: SQLAlchemy Core tables + repositories (return `domain.models` DTOs), local file storage | `domain.models` |
| `shared`   | Pydantic schemas (API contract, incl. common `schemas.base` shapes) and stateless utility functions/messages, usable from any layer | nothing app-specific   |

## Request flow example — `GET /api/v1/exams/{exam_code}`

```mermaid
sequenceDiagram
    participant Client as Client (React)
    participant API as app/api/v1/exams.py
    participant Svc as app/services/exam_service.py
    participant Rules as app/domain/rules
    participant Repo as app/infras/db/exam_repository.py
    participant DB as PostgreSQL

    Client->>API: GET /exams/{exam_code}
    API->>Svc: get_exam(exam_code)
    Svc->>Repo: find_by_code(exam_code)
    Repo->>DB: SELECT (Core query on exam table)
    DB-->>Repo: row(s)
    Repo-->>Svc: Exam DTO (dataclass)
    Svc->>Rules: validate/derive (e.g. compute total_score)
    Rules-->>Svc: Exam DTO
    Svc-->>API: Exam DTO
    API-->>Client: shared.schemas.ExamResponse (JSON)
```

### Application Orchestration Layer — `services` 

Holds no business logic of its own. It fetches DTOs from `infras` repositories and drives
`domain/rules` to fulfill one use case.

```python
# app/services/exam_service.py
def submit_attempt(exam_code: str, answers: dict[int, str]) -> Attempt:
    exam = exam_repository.find_by_code(exam_code)   # fetch DTO
    score = calculate_score(exam, answers)            # delegate to domain rule
    return attempt_repository.save(exam_code, answers, score)
```

###  Business Logic Layer — `domain`

Holds the actual rules: DTOs (`models`), `rules` (pure functions), and `value_objects`
(`Protocol`s describing just the fields a `rules` function needs, not a full DTO — so rules stay
decoupled from DTO shape and any structurally-matching object works, no inheritance needed).

```python
# app/domain/rules/scoring.py
class ScorableExam(Protocol):
    questions: list[Question]
    total_score: float

def calculate_score(exam: ScorableExam, answers: dict[int, str]) -> float: ...
```

See [howto_raise_exception.md](howto_raise_exception.md) for how `exceptions.py`,
`shared/messages.py`, and `core/exception_handlers.py` fit together when raising an error.
