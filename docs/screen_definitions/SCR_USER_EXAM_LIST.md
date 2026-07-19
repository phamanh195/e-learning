# SCR_USER_EXAM_LIST

## Purpose

Let the user browse mock exams, grouped by book, and take an exam or view its attempt history.

## Entry Points

- Main navigation (e.g. "Exams" / home).
- After login, from the Dashboard.

## Layout

- Exams are grouped by book (one section per book).
- Within a book's section, exams are displayed as cards.
- Books are paginated (pagination is per book, not per exam card).
- Books are sorted by publish date (newest first).

## Fields / Card Content

| Element        | Notes                                                        |
|----------------|---------------------------------------------------------------|
| Book title     | Section header for the group                                 |
| Book publish date | Used for sort order                                        |
| Exam name      | On each exam card                                             |
| Taken flag     | Indicates whether the user has taken this exam before        |
| Latest score   | Shown when taken flag is true; the user's most recent score  |

## Actions

- **Search book** — filters book groups by book name.
- **Take exam** (per card) — starts the exam.
- **View history** (per card) — redirects to the attempt history screen, filtered by this exam.

## Main Flow

1. User opens the exam list screen.
2. System shows books (paginated, sorted by publish date desc), each with its exams as cards.
3. Each exam card shows whether the user has taken it and, if so, the latest score.
4. User optionally searches by book name to narrow the list.
5. User clicks a card action:
   - a. **Take exam** — system starts the exam.
   - b. **View history** — system redirects to attempt history, pre-filtered by this exam.

## Alternate Flows

- **A1 — No search results**: If the search term matches no book, the system shows an empty state.
- **A2 — Exam not yet taken**: Taken flag is false and no score is shown; only "Take exam" is relevant (view history may be hidden or shown empty).

## Postconditions

- None (read-only use case); navigation continues to either the exam-taking flow or the attempt history screen.

## Wireframe (simple)

```
+----------------------------------------------------+
|  [ Search book...            ]                     |
|                                                    |
|  Book: TOEIC RC 1000 (published 2026-05-01)        |
|  +--------+  +--------+  +--------+                |
|  | Exam 1 |  | Exam 2 |  | Exam 3 |   ...          |
|  | Taken  |  | Not    |  | Taken  |                |
|  | 850    |  | taken  |  | 720    |                |
|  |[Take]  |  |[Take]  |  |[Take]  |                |
|  |[Hist.] |  |        |  |[Hist.] |                |
|  +--------+  +--------+  +--------+                |
|                                                    |
|  Book: TOEIC LC 900 (published 2026-03-15)         |
|  +--------+  +--------+                            |
|  | ...    |  | ...    |                            |
|  +--------+  +--------+                            |
|                                                    |
|              [ < Prev ]  [ Next > ]  (books)       |
+----------------------------------------------------+
```

## Flow Diagram

```mermaid
flowchart TD
    A[Open exam list] --> B[Show books paginated, sorted by publish date]
    B --> C[Show exams as cards per book, with taken flag + latest score]
    C --> D{User searches by book name?}
    D -- Yes --> E[Filter book groups]
    E --> C
    D -- No --> F{User clicks card action}
    F -- Take exam --> G[Start exam]
    F -- View history --> H[Redirect to attempt history, filtered by exam]
```

## Sequence Diagram

```mermaid
sequenceDiagram
    actor User
    participant System

    User->>System: Open exam list
    System-->>User: Books (paginated, sorted by publish date) with exam cards
    opt Search by book name
        User->>System: Enter search term
        System-->>User: Filtered book groups
    end
    alt Take exam
        User->>System: Click "Take exam"
        System-->>User: Start exam
    else View history
        User->>System: Click "View history"
        System-->>User: Redirect to attempt history (filtered by exam)
    end
```
