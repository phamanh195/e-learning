# How to Design Test Cases

Walkthrough of the `tests/` layout, what each test type is responsible for, and how much
coverage each one owes — following the layers in [project_structure.md](project_structure.md).

```
tests/
├── integrations/       # hits a real (test) database — no mocks
│   ├── api/             # HTTP endpoint → full stack → DB
│   └── repositories/    # infras/db/*_repository.py → DB
│
└── unittests/           # mocks repositories/collaborators, no DB
    ├── domain/           # rules — pure functions, no mocks needed
    └── services/          # orchestration — mocks repositories
```

## 1. `integrations/` — happy case only

Integration tests spin up a real test database, so each one is expensive: slow to run, and
the DB fixture/teardown cost scales with every case added. To keep the suite fast, integration
tests only prove the wiring works end-to-end — they are **not** where business-rule coverage
lives.

- **Cover:** one happy-case test per endpoint (`api/`) and per repository method
  (`repositories/`) — request/query goes in, expected row/response comes out.
- **Don't cover here:** validation errors, edge cases, not-found paths, business-rule branches —
  those belong in `unittests/`, where they're cheap to add.

```python
# tests/integrations/repositories/test_exam_repository.py
def test_find_by_code_returns_exam(db_session):
    seed_exam(db_session, code="TOEIC-001")

    exam = exam_repository.find_by_code("TOEIC-001")

    assert exam.code == "TOEIC-001"
```

```python
# tests/integrations/api/test_exams.py
def test_get_exam_returns_200(client, db_session):
    seed_exam(db_session, code="TOEIC-001")

    resp = client.get("/api/v1/exams/TOEIC-001")

    assert resp.status_code == 200
    assert resp.json()["code"] == "TOEIC-001"
```

If a repository method or endpoint has no meaningful failure path worth an integration
round-trip (e.g. a simple `find_by_code`), one happy-case test is enough — don't add more just
for symmetry.

## 2. `unittests/` — full coverage, everything mocked

No DB, no real I/O — repositories and other collaborators are replaced with mocks/fakes, so
cases are cheap and should cover what `integrations/` intentionally skips.

- **`domain/rules`** — pure functions, take/return DTOs or `value_objects`. No mocks needed;
  just call the function with varied input data.
- **`services`** — mock the repositories the service calls, then assert the service calls them
  correctly and handles their results/exceptions.

```python
# tests/unittests/domain/test_scoring.py
@pytest.mark.parametrize("answers,expected_score", [
    ({1: "A", 2: "B"}, 100.0),   # all correct
    ({1: "A", 2: "C"}, 50.0),    # one wrong
    ({}, 0.0),                    # no answers
])
def test_calculate_score(answers, expected_score):
    exam = make_exam(questions=[...], total_score=100.0)

    assert calculate_score(exam, answers) == expected_score
```

```python
# tests/unittests/services/test_attempt_service.py
def test_submit_attempt_saves_with_computed_score(mocker):
    exam_repository = mocker.patch("services.attempt_service.exam_repository")
    attempt_repository = mocker.patch("services.attempt_service.attempt_repository")
    exam_repository.find_by_code.return_value = make_exam(total_score=100.0)

    attempt_service.submit_attempt("TOEIC-001", {1: "A"})

    attempt_repository.save.assert_called_once()

def test_submit_attempt_raises_when_exam_not_found(mocker):
    exam_repository = mocker.patch("services.attempt_service.exam_repository")
    exam_repository.find_by_code.side_effect = NotFoundError("Exam not found")

    with pytest.raises(NotFoundError):
        attempt_service.submit_attempt("MISSING", {})
```

Cover in `unittests/`, not `integrations/`: validation failures, not-found/conflict paths, every
business-rule branch (boundary values, empty input, all-correct/all-wrong, etc.), and how a
service reacts to a repository raising.

## Decision Tree: Where Does This Test Go?

- Touches a real DB row and you just need proof the query/route works → `integrations/`
  (happy case only)
- Testing a business rule's branches/edge cases → `unittests/domain`
- Testing that a service calls the right repository methods and handles their
  results/exceptions → `unittests/services`, with repositories mocked
- Needing many input variations for the same behavior → always `unittests/` (mocks are cheap to
  vary; DB fixtures are not)
