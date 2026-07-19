# API Integration — SCR_USER_ATTEMPT_HISTORY

Screen: [SCR_USER_ATTEMPT_HISTORY](../screens/SCR_USER_ATTEMPT_HISTORY.md). Use case:
[UC_USER_VIEW_ATTEMPT_HISTORY](../usecases/UC_USER_VIEW_ATTEMPT_HISTORY.md). See
[overview.md](overview.md) for global conventions and [CONVENTIONS.md](CONVENTIONS.md) for response
envelope conventions.

The mock (`frontend/src/lib/attemptHistory.ts`) already stubs this as a future `GET /attempts`
endpoint — the contract below formalizes it and adds the two `filters/*` endpoints the screen's
select boxes need.

## 1. Use Case

### UC_USER_VIEW_ATTEMPT_HISTORY — Browse attempt history (filter by book/exam, paginate)

```mermaid
sequenceDiagram
    participant Client
    participant Server

    Note over Client: User opens Attempt History
    Client->>Server: GET /api/attempts?page=1&page_size=20
    Server-->>Client: 200 { data: [...], metadata: {...} }
    Client-->>Client: Table, sorted by attempted_at desc (A1: empty state if none)

    Note over Client: User selects a Book filter
    Client->>Server: GET /api/attempts/filters/books
    Server-->>Client: 200 { data: [{book_code, name}, ...] }
    Client-->>Client: Book select populated

    Note over Client: User chooses a book
    Client->>Server: GET /api/attempts/filters/exams?book_code=...
    Server-->>Client: 200 { data: [{exam_code, name}, ...] }
    Client-->>Client: Exam select scoped to that book (A2: exam filter reset on book change)

    Note over Client: User chooses an exam
    Client->>Server: GET /api/attempts?book_code=...&exam_code=...&page=1&page_size=20
    Server-->>Client: 200 { data: [...], metadata: {...} } (filtered)
    Client-->>Client: Reloaded table, page 1
```

Covers the screen's Main Flow (1-6) and Alternate Flows:
- **A1** (empty state) — `data` is an empty array.
- **A2** (exam filter resets when the book filter changes) — enforced client-side by simply not
  sending the stale `exam_code`.
- **A3** (entry with pre-filter, e.g. from Exam List "View history") — same endpoint, called with
  `book_code`/`exam_code` pre-applied from navigation state; not a separate contract.

Row actions on a history entry ("View detail" / "Re-attempt") are pure navigation to
[SCR_USER_EXAM_TAKING](../screens/SCR_USER_EXAM_TAKING.md); the API calls they trigger there belong
to [API_USER_EXAM_TAKING.md](API_USER_EXAM_TAKING.md), not this use case.

## 2. API Documentation

### `GET /api/attempts`

**Query parameters**

| Param | Type | Default | Max | Notes |
|---|---|---|---|---|
| book_code | string | — | — | Optional filter |
| exam_code | string | — | — | Optional filter; if set without `book_code`, the exam's own book is implied |
| page | int | 1 | — | 1-based |
| page_size | int | 20 | 50 | Matches `DEFAULT_ATTEMPT_HISTORY_PAGE_SIZE` / `MAX_ATTEMPT_HISTORY_PAGE_SIZE` already defined in `frontend/src/lib/attemptHistory.ts` |

Only completed attempts are ever returned (`completed_at IS NOT NULL`) — in-progress or cancelled
attempts have no place in history per the use case's read-only, "completed exam attempts" framing.

**Response `200 OK`**

```json
{
  "data": [
    {
      "id": 1042,
      "book_code": "ets_2026",
      "book_name": "TOEIC RC 1000",
      "exam_code": "ets_2026_03",
      "exam_name": "Test 3",
      "attempted_at": "2026-07-17T14:20:00Z",
      "correct_percent": 82,
      "score": 850
    }
  ],
  "metadata": {
    "page": 1,
    "page_size": 20,
    "total_items": 8,
    "total_pages": 1
  }
}
```

Field notes (per [database_definitions.md](../database_definitions.md)):
- `book_code`, `exam_code`, `attempted_at`, `score` map directly to `exam_attempt` columns.
- `book_name`, `exam_name` are joined from `book.name` / `exam.name`.
- `correct_percent` is derived: `round(exam_attempt.total_corrections / exam.total_questions * 100)`.

Sort is fixed at `attempted_at` desc (screen's Layout: "sort order is fixed, not
user-configurable") — no `sort` query param exists.

**Errors**: standard `401` only, per the generic error shape in
[CONVENTIONS.md](CONVENTIONS.md#error-responses-4xx5xx--400-401-).

### `GET /api/attempts/filters/books`

Distinct books the current user has at least one completed attempt in — populates the Book filter.

**Response `200 OK`**

```json
{ "data": [{ "book_code": "ets_2026", "name": "TOEIC RC 1000" }] }
```

Not paginated (small, bounded list) — no `metadata` block.

### `GET /api/attempts/filters/exams`

**Query parameters**

| Param | Type | Default | Notes |
|---|---|---|---|
| book_code | string | — | Required |

Distinct exams within `book_code` the current user has at least one completed attempt in —
populates the Exam filter once a book is selected (disabled/empty until then, per the screen's
Filters section).

**Response `200 OK`**

```json
{ "data": [{ "exam_code": "ets_2026_01", "name": "Test 1" }] }
```

Not paginated (small, bounded list) — no `metadata` block. `book_code` not matching any book is not
an error — it just yields an empty `data` array, same as "no attempts yet" (it's a filter param, not
a path resource, so nothing to 404 on).

**Errors**: standard `401` only.

## Schema Notes

None specific to this screen beyond what's already listed in [overview.md](overview.md) — attempt
history reads entirely from `exam_attempt` joined to `book`/`exam` via their `book_code`/`exam_code`
natural keys, all of which already exist.
