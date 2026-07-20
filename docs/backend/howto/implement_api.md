# How to Implement an API Endpoint

Walkthrough of adding one endpoint end-to-end, following the layers in
[project_structure.md](project_structure.md), plus a decision tree for where new code belongs.

## Example: `POST /api/v1/attempts/{exam_code}/submit`

**1. `shared/schemas/attempt.py`** — request/response shape (API contract only):

```python
class SubmitAttemptReq(BaseModel):
    answers: dict[int, str]

class AttemptResp(BaseModel):
    exam_code: str
    score: float
```

**2. `domain/rules/scoring.py`** — pure business logic, no I/O:

```python
class ScorableExam(Protocol):
    questions: list[Question]
    total_score: float

def calculate_score(exam: ScorableExam, answers: dict[int, str]) -> float: ...
```

**3. `services/attempt_service.py`** — orchestrates the use case:

```python
def submit_attempt(exam_code: str, answers: dict[int, str]) -> Attempt:
    exam = exam_repository.find_by_code(exam_code)   # fetch DTO
    score = calculate_score(exam, answers)            # delegate to domain rule
    return attempt_repository.save(exam_code, answers, score)
```

**4. `api/v1/attempts.py`** — parses HTTP, calls the service, maps to a schema:

```python
@router.post("/attempts/{exam_code}/submit")
def submit_attempt(exam_code: str, body: SubmitAttemptRequest) -> AttemptResponse:
    attempt = attempt_service.submit_attempt(exam_code, body.answers)
    return AttemptResponse(exam_code=attempt.exam_code, score=attempt.score)
```

Each file only does the one thing its layer is responsible for — the router never touches
`exam_repository`, and `calculate_score` never knows this is an HTTP request.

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

| Struct | Shape |
|---|---|
| `shared/schemas` | input/output shape of an API (`schemas/base.py` for shapes shared across routers, e.g. `ErrorResponse`, pagination envelope) |
| `domain/model` | DTO and domain entity |
| `infras/db/tables` | RDB table definition |
| `domain/value_objects` | `Protocol`, a partial entity for a specific business rule |
