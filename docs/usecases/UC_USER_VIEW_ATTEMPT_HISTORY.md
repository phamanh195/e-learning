# UC_USER_VIEW_ATTEMPT_HISTORY

## Actor

User

## Description

The user views a list of completed exam attempts (attempt history). From the list, the user can drill into a specific attempt to view its result detail, or view the flashcards generated from that attempt.

## Preconditions

- User has completed at least one exam attempt (see [UC_USER_TAKE_EXAM.md](UC_USER_TAKE_EXAM.md)).

## Main Flow

1. User opens attempt history.
2. System shows the list of completed exam attempts (e.g. book, exam name, date, score).
3. User selects an attempt from the list.
4. User chooses to view either:
   - a. **Attempt detail** — result and explanation for that attempt, or
   - b. **Attempt flashcards** — flashcards generated from that attempt (if any).
5. System shows the selected content.

## Alternate Flows

- **A1 — No flashcards generated**: If the user selects "Attempt flashcards" for an attempt with no generated flashcards, the system informs the user and offers to generate a memo (see [UC_USER_VIEW_MEMO.md](UC_USER_VIEW_MEMO.md)).
- **A2 — Empty history**: If the user has no completed attempts, the system shows an empty state.

## Postconditions

- None (read-only use case).

## Use Case Diagram

```mermaid
graph LR
    User((User))

    User --> UC1[View Attempt History List]
    User --> UC2[View Attempt Detail]
    User --> UC3[View Attempt Flashcards]

    UC1 -.-> UC2
    UC1 -.-> UC3
```

## Flow Diagram

```mermaid
flowchart TD
    A[Open attempt history] --> B[View list of completed attempts]
    B --> C[Select an attempt]
    C --> D{View detail or flashcards?}
    D -- Detail --> E[Show result + explanation]
    D -- Flashcards --> F{Flashcards exist?}
    F -- Yes --> G[Show flashcards]
    F -- No --> H[Prompt to generate memo]
```

## Sequence Diagram

```mermaid
sequenceDiagram
    actor User
    participant System

    User->>System: Open attempt history
    System-->>User: List of completed attempts
    User->>System: Select attempt
    alt View detail
        User->>System: View attempt detail
        System-->>User: Result + explanation
    else View flashcards
        User->>System: View attempt flashcards
        alt Flashcards exist
            System-->>User: Flashcards
        else No flashcards
            System-->>User: Prompt to generate memo
        end
    end
```
