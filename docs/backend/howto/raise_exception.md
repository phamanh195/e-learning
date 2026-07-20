# How to Raise an Exception

Walkthrough of raising a business-logic failure end-to-end, following the layers in
[project_structure.md](project_structure.md), plus a decision tree for when to reuse a common
exception vs. define a new one.

`exceptions.py` defines the base and the common, reusable exceptions:

```python
# exceptions.py
class AppException(Exception):
    error_code: str
    http_status: int

    def __init__(self, msg: str):
        self.message = msg
        super().__init__(msg)


class ValidationError(AppException):
    error_code = "VALIDATION_ERROR"
    http_status = 400


class NotFoundError(AppException):
    error_code = "NOT_FOUND"
    http_status = 404


class UnauthorizedError(AppException):
    error_code = "UNAUTHORIZED"
    http_status = 401


class ConflictError(AppException):
    error_code = "CONFLICT"
    http_status = 409
```

`error_code` and `http_status` are fixed per exception class; `msg` is the only thing supplied at
raise time, formatted from a template in `shared/messages.py`.

## Example: exam lookup fails

**1. `shared/messages.py`** — message string/format used in the response:

```python
class Messages:
    EXAM_NOT_FOUND = "Exam {exam_code} not found"
```

**2. Raise the common exception, no new class needed:**

```python
# infras/db/exam_repository.py or services/exam_service.py
def find_by_code(exam_code: str) -> Exam:
    row = ...
    if row is None:
        raise NotFoundError(Messages.EXAM_NOT_FOUND.format(exam_code=exam_code))
    return _to_exam(row)
```

**3. `core/exception_handlers.py`** — the only place that turns `AppException` into a response:

```python
@app.exception_handler(AppException)
def handle_app_exception(request: Request, exc: AppException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.http_status,
        content=ErrorResponse(error_code=exc.error_code, message=exc.message).model_dump(),
    )
```

`api/*` never catches `AppException` itself — it lets it propagate and relies on the registered
handler to shape the response.

## Decision Tree: Which Exception Do I Raise?

- Reuse `ValidationError` / `NotFoundError` / `UnauthorizedError` / `ConflictError` for the
  common cases — they already carry the right `http_status` and a generic `error_code`
- Only define a new `AppException` subclass (with its own `error_code`) when a specific business
  rule needs to be distinguished by callers/clients (e.g. the frontend branches on
  `EXAM_ALREADY_SUBMITTED` vs. a generic conflict) — not just because the message text differs
- Always add the message text/format to `shared/messages.py` first; never inline a raw string at
  the raise site
