# UC_USER_TAKE_EXAM

## Actor

User

## Description

The user browses available mock TOEIC exams grouped by book, selects an exam, takes it under a countdown timer, and receives the result with its (pre-generated) explanation once finished (by timeout or manual submission).

## Preconditions

- At least one book with one or more exams exists in the system (e.g. ETS 2025 → Test 1).

## Main Flow

1. User views the list of exams, grouped by book (e.g. ETS 2025 → Test 1, Test 2, ...).
2. User selects a book, then selects an exam within it (e.g. Test 1).
3. User starts the exam.
4. System starts a countdown timer for the exam duration.
5. User answers questions until either:
   - a. Timer reaches zero (**timeout**), or
   - b. User submits the exam manually (**complete**).
6. System grades the exam and shows the result.
7. System shows the explanation for the result.

## Alternate Flows

- **A1 — Timeout**: If the countdown reaches zero before the user submits, the system auto-submits the current answers and proceeds to grading (step 6).
- **A2 — Manual submit**: User submits before time runs out; system stops the timer and proceeds to grading (step 6).

## Postconditions

- Exam attempt is recorded with score and answers.
- Result and its pre-generated explanation are available for later review (see View Memo, View Attempt History use cases in [overview.md](overview.md)).

## Use Case Diagram

```mermaid
graph LR
    User((User))

    User --> UC1[View Exam List by Book]
    User --> UC2[Select Exam]
    User --> UC3[Start Exam]
    User --> UC4[Submit Exam]
    UC4 --> UC5[View Result]
    UC5 --> UC6[View Explanation]

    UC1 -.-> UC2
    UC2 -.-> UC3
    UC3 -.-> UC4
```

## Flow Diagram

```mermaid
flowchart TD
    A[View list of exams grouped by book] --> B[Select book, e.g. ETS 2025]
    B --> C[Select exam, e.g. Test 1]
    C --> D[Start exam]
    D --> E[Countdown timer starts]
    E --> F{Timeout or user submits?}
    F -- Timeout --> G[Auto-submit answers]
    F -- User submits --> H[Submit answers]
    G --> I[Grade exam]
    H --> I[Grade exam]
    I --> J[Show result]
    J --> K[Show explanation]
```

## Sequence Diagram

```mermaid
sequenceDiagram
    actor User
    participant System

    User->>System: View exam list (grouped by book)
    System-->>User: Books and exams (e.g. ETS 2025 -> Test 1)
    User->>System: Select exam & start
    System-->>User: Countdown timer begins
    alt Timeout
        System->>System: Auto-submit current answers
    else Manual submit
        User->>System: Submit exam
    end
    System->>System: Grade exam
    System-->>User: Show result
    System-->>User: Show explanation
```
