# API Integration — SCR_USER_EXAM_LIST

Screen: [SCR_USER_EXAM_LIST](../screens/SCR_USER_EXAM_LIST.md). See [overview.md](overview.md) for
global conventions and [CONVENTIONS.md](CONVENTIONS.md) for baseline response shapes.

## 1. Use Case — Browse exams by book (search + paginate)

```mermaid
sequenceDiagram
    participant Client
    participant Server

    Note over Client: User opens Exam List
    Client->>Server: GET /api/books?page=1&page_size=5
    Server-->>Client: 200 {data: [...books], metadata}
    Client-->>Client: Book sections with exam cards (Taken flag + latest score where applicable)

    opt Search by book name
        Note over Client: User types in search box
        Client->>Server: GET /api/books?search=RC&page=1&page_size=5
        Server-->>Client: 200 {data: [...matching], metadata}
        Client-->>Client: Filtered book groups (or empty state, A1)
    end

    opt Paginate books
        Note over Client: User clicks Next/Prev
        Client->>Server: GET /api/books?page=2&page_size=5
        Server-->>Client: 200 {data: [...page 2], metadata}
        Client-->>Client: Next set of book sections
    end
```

Covers the screen's Main Flow (1-4) and Alternate Flow A1 (no search results → empty state).
Pagination is per-book (a page of books, each with all of its exams), matching the screen's Layout
note "Books are paginated (pagination is per book, not per exam card)".

## 2. API Documentation

### `GET /api/books`

**Query parameters**

| Param | Type | Default | Max | Notes |
|---|---|---|---|---|
| search | string | — | — | Case-insensitive substring match on `book.name`; omitted/empty = no filter |
| page | int | 1 | — | 1-based |
| page_size | int | 5 | 20 | Values above the max are clamped, not rejected |

**Response `200 OK`**

```json
{
  "data": [
    {
      "book_code": "ets_2026",
      "name": "TOEIC RC 1000",
      "created_at": "2026-05-01T00:00:00Z",
      "exams": [
        {
          "exam_code": "ets_2026_01",
          "name": "Test 1",
          "duration_seconds": 7200,
          "total_questions": 200,
          "taken": true,
          "latest_score": 850,
          "latest_correct_percent": 86,
          "latest_attempted_at": "2026-06-12T09:40:00Z"
        }
      ]
    }
  ],
  "metadata": {
    "page": 1,
    "page_size": 5,
    "total_items": 6,
    "total_pages": 2
  }
}
```

| Response field | Source (`database_definitions.md`) |
|---|---|
| `book_code` | `book.book_code` |
| `name` (book) | `book.name` |
| `created_at` | `book.created_at` — `data` is sorted by this, newest first |
| `exam_code` | `exam.exam_code` |
| `name` (exam) | `exam.name` |
| `duration_seconds` | `exam.duration_seconds` |
| `total_questions` | `exam.total_questions` |
| `taken` | `true` if the user has any `exam_attempt` for that `exam_code` |
| `latest_score` | `exam_attempt.score` of the user's latest completed attempt; `null` if none |
| `latest_correct_percent` | derived from `exam_attempt.total_corrections` / `exam.total_questions`; `null` if none |
| `latest_attempted_at` | `exam_attempt.attempted_at` of the latest completed attempt; `null` if none |

**Errors**: standard `401` only (see [CONVENTIONS.md](CONVENTIONS.md) for the error envelope) — no
other failure modes (read-only, no path params to get wrong).
