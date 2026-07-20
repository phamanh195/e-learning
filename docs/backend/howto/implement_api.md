# How to Implement an API Endpoint

Walkthrough of adding one endpoint end-to-end, following the layers in
[project_structure.md](project_structure.md), plus a decision tree for where new code belongs.

## Example: `POST /api/attempts` (submit an attempt)

**1. `shared/schemas/attempt.py`** — request/response shape (API contract). Services accept and
return these directly, so this is also the service method's input/output type, not just the
router's:

```python
class SubmitAttemptRequest(BaseModel):
    exam_code: str
    answers: dict[str, str]

class SubmitAttemptResult(BaseModel):
    attempt_id: int
    score: float
```

**2. `domain/rules/scoring.py`** — pure business logic, no I/O. Rules stay schema-free: they work
with `domain/models` DTOs or `value_objects`, never `shared/schemas`:

```python
class ScorableExam(Protocol):
    questions: list[Question]
    total_score: float

def calculate_score(exam: ScorableExam, total_corrections: int) -> float: ...
```

**3. `repositories/attempt_repository.py`** — a class wrapping an `AsyncConnection`, one method
per query, rows converted to `domain/models` DTOs by hand (repositories never see `shared/schemas`):

```python
class AttemptRepository:
    def __init__(self, conn: AsyncConnection) -> None:
        self._conn = conn

    async def save(
        self, user_id: int, exam_code: str, answers: dict[str, str], score: float
    ) -> Attempt:
        row = (await self._conn.execute(insert(attempt_table).values(...).returning(attempt_table))).first()
        return _to_attempt(row)
```

**4. `services/attempt_service.py`** — a class that takes its repositories as constructor args,
orchestrates the use case, and converts between `domain/models` DTOs and `shared/schemas` at its
own boundary — this is the only layer that talks both languages:

```python
class AttemptService:
    def __init__(
        self, attempt_repository: AttemptRepository, exam_repository: ExamRepository
    ) -> None:
        self._attempt_repository = attempt_repository
        self._exam_repository = exam_repository

    async def submit_attempt(self, body: SubmitAttemptRequest) -> SubmitAttemptResult:
        exam = await self._exam_repository.find_by_code(body.exam_code)   # fetch DTO
        if exam is None:
            raise NotFoundError(Messages.EXAM_NOT_FOUND.format(exam_code=body.exam_code))
        total_corrections = count_corrections(exam, body.answers)          # delegate to domain rule
        score = calculate_score(exam, total_corrections)                   # delegate to domain rule
        attempt = await self._attempt_repository.save(body.exam_code, body.answers, score)
        return SubmitAttemptResult(attempt_id=attempt.id, score=attempt.score)
```

**5. `core/dependencies.py`** — wire the repository and service as `Depends` providers so the
router never constructs them directly:

```python
def get_attempt_repository(conn: DbConnection) -> AttemptRepository:
    return AttemptRepository(conn)

AttemptRepositoryDep = Annotated[AttemptRepository, Depends(get_attempt_repository)]

def get_attempt_service(
    attempt_repository: AttemptRepositoryDep, exam_repository: ExamRepositoryDep
) -> AttemptService:
    return AttemptService(attempt_repository, exam_repository)

AttemptServiceDep = Annotated[AttemptService, Depends(get_attempt_service)]
```

**6. `api/v1/attempts.py`** — parses HTTP, calls the service, forwards its schema result as-is. No
DTO-to-schema mapping happens here anymore — the service already returned the response schema:

```python
@router.post("", status_code=201)
async def submit_attempt(
    body: SubmitAttemptRequest, attempt_service: AttemptServiceDep
) -> DataResponse[SubmitAttemptResult]:
    result = await attempt_service.submit_attempt(body)
    return DataResponse(data=result)
```

Each file only does the one thing its layer is responsible for — the router never touches
`AttemptRepository` directly (only `AttemptServiceDep`), and `calculate_score` never knows this
is an HTTP request. Repositories and services are always classes: a repository takes an
`AsyncConnection`, a service takes its repositories — never a bare module of functions.

## Decision Tree: Where Does This Code Go?

### When to Write `domain/rules`

- Business logic that doesn't work with the database → goes straight in `domain/rules`
- Business logic that needs data → `services` orchestrates: fetch from DB, get entities/
  `value_objects`, then pass them into `rules`

### When to Use `domain/value_objects`

- The parameter is complex and maps to a meaningful entity (not a simple scalar) →
  `value_objects`
- A value object is usually a **partial entity** — just the fields that specific business logic
  needs, not the full entity

### When to Use `schemas` vs `model` vs `tables` vs `value_objects`

Same data, one struct per purpose — never reuse one in another layer:

| Struct | Shape | Used by |
|---|---|---|
| `shared/schemas` | input/output shape of an API (`schemas/base.py` for shapes shared across routers, e.g. `ErrorResponse`, pagination envelope) | `api` and `services` (services accept/return these directly — no separate service-only DTO for the same shape) |
| `domain/model` | DTO and domain entity | `repositories`, `domain/rules`, and `services` internally (before converting to a `schemas` return type) |
| `infras/db/tables` | RDB table definition | `repositories` only |
| `domain/value_objects` | `Protocol`, a partial entity for a specific business rule | `domain/rules` |

`domain/model` and `shared/schemas` stay separate even when a pair looks field-for-field
identical (e.g. `ExamSummary` vs. an exam catalog DTO) — `repositories`/`rules` must never import
`pydantic`, and the API contract must be free to change shape without touching them. The
`services` layer is the seam that converts one into the other; nothing below it ever sees
`shared/schemas`, and nothing above it (`api`) ever sees `domain/model`.
