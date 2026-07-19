# API Integration — SCR_USER_EXAM_TAKING

Screen: [SCR_USER_EXAM_TAKING](../screens/SCR_USER_EXAM_TAKING.md). Use case:
[UC_USER_TAKE_EXAM](../usecases/UC_USER_TAKE_EXAM.md). See [overview.md](overview.md) for global
conventions and [CONVENTIONS.md](CONVENTIONS.md) for baseline response/error shapes.

Until the user submits, the exam runs entirely on the frontend — Prepare, Start, answering, timer,
and Cancel are all client-side state with no server calls. The server only gets involved twice: once
to hand over the questions (without the answer key), and once to grade the final answers. No
in-progress attempt exists server-side, so there is no autosave/resume contract and nothing to
clean up on cancel.

## 1. Use Cases

### UC — Prepare → Start → Answer → Cancel (all client-side)

```mermaid
sequenceDiagram
    participant Client
    participant Server

    Note over Client: User clicks "Take exam" (from Exam List)
    Client->>Server: GET /api/exams/{exam_code}
    Server-->>Client: 200 {data: exam} (questions without correct_answer/explaination)
    Client-->>Client: Prepare mode (exam summary, static timer, Start)

    Note over Client: User clicks "Start"
    Client-->>Client: Record started_at = now(), In Progress mode, Q1 + PDF preview
    Client-->>Client: Local countdown from started_at + exam.duration_seconds

    loop User answers questions
        Client-->>Client: Update local answer map + "Completed X/Y" (no API call)
    end

    opt User clicks Cancel (or Back while In Progress) -> confirm modal -> Confirm
        Client-->>Client: Discard local attempt state, navigate to SCR_USER_EXAM_LIST
    end
```

A page refresh during Prepare/In Progress loses all local state — accepted, since nothing is
persisted until submit.

### UC — Submit (manual or timeout) → Result

```mermaid
sequenceDiagram
    participant Client
    participant Server

    alt Manual submit
        Note over Client: User clicks Submit -> confirm modal -> Confirm
    else Timeout
        Client->>Client: started_at + exam.duration_seconds reached, auto-trigger submit (no confirm modal)
    end
    Client->>Server: POST /api/attempts {exam_code, attempted_at, completed_at, answers}
    Server-->>Client: 201 {data: {attempt_id, total_corrections, total_questions, score, completed_at}}
    Client-->>Client: Result modal (score, percentage, TOEIC Reading scaled score)
```

This single call both creates and grades the attempt. `attempted_at` and `completed_at` are both
computed client-side and sent as-is — the server can't derive `completed_at` from
`attempted_at + exam.duration_seconds` because Pause/Resume is client-side time the server never
sees, so the client is the only side that knows the actual elapsed wall-clock time. `answers` is the
full local answer map. This is the first point the attempt exists on the server at all.

### UC — Review (from Result modal, or from Attempt History)

```mermaid
sequenceDiagram
    participant Client
    participant Server

    alt From Result modal
        Note over Client: User clicks "View detail" on Result modal
    else Direct entry (from Attempt History "View attempt detail")
        Note over Client: User clicks "View attempt detail"
    end
    Client->>Server: GET /api/attempts/{attempt_id}
    Server-->>Client: 200 {data: attempt} (with correct_answer/explaination)
    Client-->>Client: Review mode — green/red highlights, explanations, "Correct X/Y" + TOEIC score
```

The Result modal's `attempt_id` (returned by submit) is what this navigates with — the modal no
longer just closes, it takes the user straight into Review mode for that attempt.

## 2. API Documentation

### `GET /api/exams/{exam_code}`

Returns exam metadata and questions without the answer key.

**Response `200`**

```json
{
  "data": {
    "exam_code": "ets_2026_01",
    "book_code": "ets_2026",
    "book_name": "TOEIC RC 1000",
    "name": "Test 1",
    "duration_seconds": 7200,
    "total_questions": 200,
    "total_score": 495,
    "questions": [
      {
        "id": 1,
        "part": 5,
        "passage": "",
        "question": "The manager asked all staff to submit their reports ______ Friday afternoon.",
        "options": { "A": "by", "B": "among", "C": "into", "D": "onto" },
        "page": 2,
        "preview_url": "/exam-pages/ets_2026/page_0002.jpg"
      }
    ]
  }
}
```

`preview_url` is resolved server-side from `questions[].page` to a static asset path.

**Errors**: `404 not_found` if `exam_code` doesn't exist.

### `POST /api/attempts`

Creates and grades the attempt in one call — the only write in the whole flow.

**Request**

```json
{ "exam_code": "ets_2026_01", "attempted_at": "2026-07-19T10:00:00Z", "completed_at": "2026-07-19T11:42:00Z", "answers": { "1": "A", "2": "C" } }
```

Both timestamps are computed client-side (`attempted_at` at Start, `completed_at` at submit,
excluding paused time) since pausing is client-only state the server has no visibility into.

**Response `201`**

```json
{ "data": { "attempt_id": 5001, "total_corrections": 172, "total_questions": 200, "score": 460, "completed_at": "2026-07-19T11:42:00Z" } }
```

`score` uses the standard TOEIC Reading scaled-score conversion table (5–495) per the screen's
Result Modal spec.

**Errors**: `404 not_found` if `exam_code` doesn't exist.

### `GET /api/attempts/{attempt_id}`

Returns a completed attempt for Review mode.

**Response `200`**

```json
{
  "data": {
    "attempt_id": 5001,
    "exam_code": "ets_2026_01",
    "book_code": "ets_2026",
    "book_name": "TOEIC RC 1000",
    "name": "Test 1",
    "total_questions": 200,
    "total_corrections": 172,
    "score": 460,
    "completed_at": "2026-07-19T11:42:00Z",
    "answers": { "1": "A", "2": "C" },
    "questions": [
      {
        "id": 1,
        "part": 5,
        "passage": "",
        "question": "...",
        "options": { "A": "by", "B": "among", "C": "into", "D": "onto" },
        "correct_answer": "A",
        "explaination": "\"By\" is used with a deadline to mean \"no later than.\"",
        "page": 2,
        "preview_url": "/exam-pages/ets_2026/page_0002.jpg"
      }
    ]
  }
}
```

**Errors**: `404 not_found` if not the caller's attempt.
