# SCR_USER_ATTEMPT_HISTORY

## Purpose

Let the user browse their completed exam attempts, filter by book/exam, and drill into a specific attempt's detail or re-attempt it.

## Entry Points

- Main navigation (e.g. "History").
- From [SCR_USER_EXAM_LIST.md](SCR_USER_EXAM_LIST.md) "View history" action (pre-filtered by exam).

## Layout

- Attempts are shown as a table, one row per attempt.
- Filter bar above the table (book select, exam select).
- Pagination below the table.
- Sorted by attempt date (newest first); sort order is fixed, not user-configurable.

## Fields / Columns

| Column           | Notes                                                  |
|------------------|---------------------------------------------------------|
| ID               | Attempt identifier                                     |
| Book name        | Book the exam belongs to                               |
| Exam name        | Exam taken                                             |
| Attempt at       | Timestamp the attempt was completed                    |
| Correct percent  | % of questions answered correctly                      |
| TOEIC score      | Scaled score for the attempt                           |

## Filters

- **Book** — select box, lists books the user has attempted; default is all books.
- **Exam** — select box, options depend on the selected book; disabled/empty until a book is selected; default is all exams within the selected book.

## Pagination

- Default page size: 20.
- Max page size: 50.

## Actions

- **View attempt detail** (per row) — navigates to the attempt's result/explanation screen.
- **Re-attempt** (per row) — starts a new attempt of the same exam.

## Main Flow

1. User opens attempt history.
2. System shows attempts (page 1, size 20), sorted by attempt date desc.
3. User optionally selects a book filter.
   - System narrows the exam filter's options to exams within that book.
4. User optionally selects an exam filter (from the book-scoped list).
5. System reloads the table with matching attempts, page 1.
6. User navigates pages (page size up to 50).
7. User picks a row action:
   - a. **View attempt detail** — system navigates to the attempt's result/explanation.
   - b. **Re-attempt** — system starts a new attempt of that exam.

## Alternate Flows

- **A1 — No attempts**: If the user has no completed attempts (or none match the filters), the system shows an empty state.
- **A2 — Exam filter reset**: If the user changes the book filter after having selected an exam, the exam filter resets (since the previous exam may not belong to the new book).
- **A3 — Entry with pre-filter**: When arriving from [SCR_USER_EXAM_LIST.md](SCR_USER_EXAM_LIST.md), the exam (and its book) filter is pre-applied.

## Postconditions

- None (read-only use case); navigation continues to either the attempt detail screen or a new exam attempt (see [UC_USER_TAKE_EXAM.md](../usecases/UC_USER_TAKE_EXAM.md)).

## Wireframe (simple)

```
+----------------------------------------------------------------+
|  Book: [ All books      v ]   Exam: [ All exams       v ]      |
|                                                                  |
|  ID   | Book          | Exam        | Attempt at        | %  | Score |
|  ----------------------------------------------------------------------
|  1042 | TOEIC RC 1000  | Test 3      | 2026-07-17 14:20 | 82 | 850  [View] [Re-attempt]
|  1038 | TOEIC RC 1000  | Test 2      | 2026-07-10 09:05 | 74 | 780  [View] [Re-attempt]
|  1021 | TOEIC LC 900   | Test 1      | 2026-06-30 19:40 | 65 | 690  [View] [Re-attempt]
|  ...                                                             |
|                                                                  |
|              [ < Prev ]   Page 1   [ Next > ]   Size: [20 v]   |
+----------------------------------------------------------------+
```

## Flow Diagram

```mermaid
flowchart TD
    A[Open attempt history] --> B[Show attempts, page 1 size 20, sorted by attempt date desc]
    B --> C{User selects book filter?}
    C -- Yes --> D[Narrow exam filter options to that book]
    D --> E{User selects exam filter?}
    C -- No --> E
    E -- Yes --> F[Reload table filtered, page 1]
    E -- No --> F
    F --> G{User picks row action}
    G -- View detail --> H[Navigate to attempt detail]
    G -- Re-attempt --> I[Start new attempt of exam]
```

## Sequence Diagram

```mermaid
sequenceDiagram
    actor User
    participant System

    User->>System: Open attempt history
    System-->>User: Attempts page 1 (size 20), sorted by attempt date desc
    opt Filter by book
        User->>System: Select book
        System-->>User: Exam filter options scoped to book
    end
    opt Filter by exam
        User->>System: Select exam
        System-->>User: Filtered attempts, page 1
    end
    opt Paginate
        User->>System: Request page N (size <= 50)
        System-->>User: Attempts for page N
    end
    alt View detail
        User->>System: Click "View attempt detail"
        System-->>User: Attempt result/explanation
    else Re-attempt
        User->>System: Click "Re-attempt"
        System-->>User: Start new exam attempt
    end
```
