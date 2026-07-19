# API Integration — Memo / Flashcards (Draft)

Use case: [UC_USER_VIEW_MEMO](../usecases/UC_USER_VIEW_MEMO.md), plus the "View Attempt Flashcards"
branch of [UC_USER_VIEW_ATTEMPT_HISTORY](../usecases/UC_USER_VIEW_ATTEMPT_HISTORY.md).

**No `SCR_*` screen document exists for this yet** — `docs/usecases/screen_definitions/` is empty,
and neither [SCR_USER_EXAM_TAKING](../screens/SCR_USER_EXAM_TAKING.md)'s Review mode nor
[SCR_USER_ATTEMPT_HISTORY](../screens/SCR_USER_ATTEMPT_HISTORY.md) currently has UI for selecting
questions, triggering generation, or viewing the resulting flashcards. The endpoints below are
derived directly from the use case's Main/Alternate Flows since those are detailed enough to design
against; treat this doc as a proposal to validate once a screen spec exists, not a finalized
contract like the other five. See [overview.md](overview.md) for global conventions.

## 1. Use Cases

### UC — Generate memo from selected questions

```mermaid
sequenceDiagram
    participant Client
    participant Server
    participant ThirdParty as 3rd Party (LLM)

    Note over Client: On exam result, user selects one or more questions and clicks "Generate memo"
    alt No questions selected
        Client-->>Client: Block action, prompt to select at least one (A1)
    else At least one selected
        Client->>Server: POST /api/attempts/{attemptId}/memos {questionIds}
        Server-->>Client: 202 {memoId, status: processing}
        Client-->>Client: "Generating..." indicator
        Server->>ThirdParty: Selected questions -> summarize & analyze knowledge points
        alt LLM succeeds
            ThirdParty-->>Server: Flashcard content
            Server->>Server: Mark memo completed, store flashcards
        else LLM fails/times out
            Server->>Server: Mark memo failed
        end
    end

    loop Poll while processing
        Client->>Server: GET /api/memos/{memoId}
        Server-->>Client: 200 {status: processing}
    end
    alt Completed
        Server-->>Client: 200 {status: completed, flashcards}
        Client-->>Client: Notify generation complete (step 7); user opens flashcards (step 8)
    else Failed
        Server-->>Client: 200 {status: failed}
        Client-->>Client: Error + retry option (A2)
        Note over Client: User clicks Retry
        Client->>Server: POST /api/memos/{memoId}/retry
        Server->>ThirdParty: Retry same selected questions
    end
```

Generation is modeled as async (`202` + poll) rather than a single blocking request because it's an
LLM call, which the use case's own Alternate Flow A2 ("LLM call fails or times out") already implies
can be slow/unreliable enough to need a retry — a synchronous request risks the client timing out
its own HTTP call before the LLM responds.

### UC — View flashcards for an attempt

```mermaid
sequenceDiagram
    participant Client
    participant Server

    Note over Client: User selects "View Attempt Flashcards" for an attempt
    Client->>Server: GET /api/attempts/{attemptId}/memos
    alt No memos exist
        Server-->>Client: 200 []
        Client-->>Client: "No flashcards yet" + offer to generate (A1 of UC_USER_VIEW_ATTEMPT_HISTORY)
    else Memos exist
        Server-->>Client: 200 [{memoId, status, questionIds, createdAt}, ...]
        Client->>Server: GET /api/memos/{memoId} (for the one the user opens)
        Server-->>Client: 200 {status: completed, flashcards}
        Client-->>Client: Flashcards
    end
```

## 2. API Documentation

### `POST /api/attempts/{attemptId}/memos`

**Request**: `{ "questionIds": [12, 15, 20] }`

**Response `202 Accepted`**: `{ "memoId": 301, "status": "processing" }`

**Errors**

| Status | `error` | When |
|---|---|---|
| 400 | `validation_error` | `questionIds` empty (use case A1 — "no questions selected") |
| 404 | `not_found` | `attemptId` not the caller's, or a `questionId` doesn't belong to that attempt's exam |
| 409 | `attempt_not_completed` | Attempt isn't graded yet — memo generation only makes sense on a completed attempt's questions |

### `GET /api/attempts/{attemptId}/memos`

List of memo sets generated from a given attempt (an attempt can have more than one, since the use
case allows generating from different subsets of questions at different times).

**Response `200 OK`**: `[{ "memoId": 301, "status": "completed", "questionIds": [12, 15, 20], "createdAt": "...", "completedAt": "..." }]`

### `GET /api/memos/{memoId}`

**Response `200 OK`**

```json
{
  "memoId": 301,
  "status": "completed",
  "flashcards": [
    { "questionId": 12, "front": "by vs. until — deadline prepositions", "back": "\"By\" marks a deadline (no later than); \"until\" marks a duration that stops at that point." }
  ]
}
```

`status` is one of `processing` / `completed` / `failed`. `flashcards` is present only when
`completed`.

### `POST /api/memos/{memoId}/retry`

Re-runs generation for the same `questionIds` after a `failed` status (use case A2).

**Response `202 Accepted`**: `{ "memoId": 301, "status": "processing" }`

**Errors**: `409 {error: not_failed}` if called on a memo that isn't in `failed` status.

## Schema Notes

**Gap**: no table backs any of this yet. Proposed addition, following the same jsonb-blob style
already used for `exam.questions` / `exam_attempt.answers` in
[database_definitions.md](../database_definitions.md):

```mermaid
erDiagram
    EXAM_ATTEMPT ||--o{ MEMO : "generates"

    MEMO {
        bigserial id PK
        bigint exam_attempt_id FK
        jsonb question_ids
        text status
        jsonb flashcards
        timestamptz created_at
        timestamptz completed_at
    }
```

| Column | Type | Constraints |
|---|---|---|
| id | bigserial | PK |
| exam_attempt_id | bigint | NOT NULL, FK -> exam_attempt.id |
| question_ids | jsonb | NOT NULL — array of question ids the memo was generated from |
| status | text | NOT NULL — `processing` \| `completed` \| `failed` |
| flashcards | jsonb | NULL until `completed` — array of `{ questionId, front, back }` |
| created_at | timestamptz | NOT NULL, DEFAULT now() |
| completed_at | timestamptz | NULL until generation finishes (success or failure) |

This should be reviewed alongside a real screen design for the memo/flashcard UI before being
treated as final — question selection UI, how flashcards are displayed/organized, and whether
flashcards support editing or deletion are all open per the use case being marked "(Draft)".
