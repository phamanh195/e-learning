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
│   │   └── rules/                # pure business logic/validation (e.g. scoring rules, exam page
│   │                              # preview path convention, attempt state transitions) —
│   │                              # takes/returns DTOs or value_objects, no DB or HTTP
│   │
│   ├── services/
│   │   ├── exam_service.py      # ExamService — orchestrates domain rules + repositories for exam use cases
│   │   ├── attempt_service.py   # AttemptService — orchestrates attempt use cases
│   │   └── auth_service.py      # AuthService — orchestrates auth use cases
│   │
│   ├── repositories/
│   │   ├── exam_repository.py     # ExamRepository — SQL via Core, rows -> domain DTOs (dataclass)
│   │   ├── user_repository.py     # UserRepository
│   │   └── attempt_repository.py  # AttemptRepository
│   │
│   ├── infras/
│   │   ├── db/
│   │   │   ├── tables.py         # SQLAlchemy Core `Table` definitions (schema)
│   │   │   └── engine.py         # async engine/connection setup
│   │   └── storage/
│   │       └── file_storage.py   # FileStorage protocol (static/presigned view/upload URLs) +
│   │                              # LocalFileStorage implementation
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
│           └── auth.py            # Pydantic request/response models — API contract, accepted
│                                   # and returned directly by `services` (never by `domain`/
│                                   # `repositories`, which stay on `domain.models` DTOs)
│
├── tests/                   # test suite, mirrors app/ package layout
└── pyproject.toml           # dependencies, tooling config
```

## Layer Architecture

| Layer      | Responsibility                                                                 | Depends on            |
|------------|------------------------------------------------------------------------------------|------------------------|
| `api`      | Parse HTTP request → `shared.schemas`, call a service, forward its schema result as the response (no DTO-to-schema mapping — the service already did it) | `services`, `shared.schemas`, `core.dependencies` |
| `core`     | Cross-cutting app plumbing: config, security, middleware, DI wiring, exception handler registration | `exceptions`, `shared.schemas.base` |
| `exceptions` | `AppException` + common subclasses (`ValidationError`, `NotFoundError`, `UnauthorizedError`, `ConflictError`) raised by `domain`/`services` to signal a business-logic failure | — |
| `domain`   | DTOs (`models`), `enums`, `constants`, and business logic (`rules`) — `rules` functions accept either a full DTO or a narrower `value_objects` protocol, whichever fits. Never imports `shared.schemas` | nothing outside `domain`, may raise `exceptions` |
| `services` | Orchestrate one use case: accept/return `shared.schemas` at the method boundary, fetch DTOs from repositories, pass them (or a subset) into `rules`, then build the result schema. This is the only layer that converts between `domain.models` DTOs and `shared.schemas`. Services and repositories are classes — each service takes its repositories as constructor args, wired per-request in `core.dependencies` | `domain`, `repositories`, `shared.schemas`, may raise `exceptions` |
| `repositories` | Async SQLAlchemy Core queries against `infras.db.tables`, rows -> `domain.models` DTOs. Never imports `shared.schemas` | `domain.models`, `infras.db` |
| `infras`   | SQLAlchemy Core table definitions + async engine/connection, `FileStorage` implementations (e.g. `LocalFileStorage`) | `domain.models` |
| `shared`   | Pydantic schemas (API contract, incl. common `schemas.base` shapes) and stateless utility functions/messages, usable from any layer | nothing app-specific   |

## Request flow example — `GET /api/v1/exams/{exam_code}`

```mermaid
sequenceDiagram
    participant Client as Client (React)
    participant API as app/api/v1/exams.py
    participant Svc as app/services/exam_service.py
    participant Rules as app/domain/rules
    participant Repo as app/repositories/exam_repository.py
    participant DB as PostgreSQL

    Client->>API: GET /exams/{exam_code}
    API->>Svc: exam_service.get_exam(exam_code)
    Svc->>Repo: exam_repository.find_by_code(exam_code)
    Repo->>DB: SELECT (Core query on exam table)
    DB-->>Repo: row(s)
    Repo-->>Svc: Exam DTO (dataclass)
    Svc->>Rules: validate/derive (e.g. compute total_score)
    Rules-->>Svc: Exam DTO
    Svc-->>API: shared.schemas.ExamDetail (built by the service from the DTO)
    API-->>Client: ExamDetail (JSON)
```

### Application Orchestration Layer — `services`

Holds no business logic of its own — that stays in `domain/rules`. Each service is a class that
takes its repositories as constructor args (wired per-request via `core.dependencies`, one
instance per request since each gets a fresh DB connection). A service method accepts/returns
`shared.schemas` types at its boundary, but internally fetches `domain.models` DTOs from
repositories and drives `domain/rules` with them — it's the one layer allowed to touch both
worlds, converting DTO -> schema right before returning.

```python
# app/services/attempt_service.py
class AttemptService:
    def __init__(
        self, attempt_repository: AttemptRepository, exam_repository: ExamRepository
    ) -> None:
        self._attempt_repository = attempt_repository
        self._exam_repository = exam_repository

    async def submit_attempt(
        self, user_id: int, body: SubmitAttemptRequest
    ) -> SubmitAttemptResult:
        exam = await self._exam_repository.find_by_code(body.exam_code)   # fetch DTO
        if exam is None:
            raise NotFoundError(Messages.EXAM_NOT_FOUND.format(exam_code=body.exam_code))
        total_corrections = count_corrections(exam, body.answers)          # delegate to domain rule
        score = calculate_score(exam, total_corrections)                   # delegate to domain rule
        attempt = await self._attempt_repository.save(
            user_id, body.exam_code, body.attempted_at, body.answers, total_corrections, score
        )
        return SubmitAttemptResult(attempt_id=attempt.id, score=attempt.score)
```

```python
# app/repositories/attempt_repository.py — same shape: a class wrapping an AsyncConnection
class AttemptRepository:
    def __init__(self, conn: AsyncConnection) -> None:
        self._conn = conn

    async def save(self, user_id: int, exam_code: str, ...) -> Attempt: ...
```

`core.dependencies` wires each request's chain — one `Depends` provider per repository/service,
composed with FastAPI's dependency injection:

```python
# app/core/dependencies.py
def get_attempt_repository(conn: DbConnection) -> AttemptRepository:
    return AttemptRepository(conn)

AttemptRepositoryDep = Annotated[AttemptRepository, Depends(get_attempt_repository)]

def get_attempt_service(
    attempt_repository: AttemptRepositoryDep, exam_repository: ExamRepositoryDep
) -> AttemptService:
    return AttemptService(attempt_repository, exam_repository)

AttemptServiceDep = Annotated[AttemptService, Depends(get_attempt_service)]
```

Routers then depend on `AttemptServiceDep` directly — never on a repository.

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
