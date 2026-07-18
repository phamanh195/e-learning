# UC_USER_VIEW_MEMO (Draft)

## Actor

User

## Description

After taking an exam and viewing its result, the user selects specific questions and requests memo generation. The system combines the selected questions with an LLM to summarize and analyze the underlying knowledge, then generates flashcards. The user can view the flashcards once generation completes.

## Preconditions

- User has completed an exam and is viewing the exam result (see [UC_USER_TAKE_EXAM.md](UC_USER_TAKE_EXAM.md)).

## Main Flow

1. User views the exam result, with the list of questions from the attempt.
2. User selects one or more questions to generate a memo from.
3. User starts memo generation.
4. System sends the selected questions to the LLM to summarize and analyze the underlying knowledge.
5. LLM returns flashcard content (summary/key knowledge points).
6. System generates flashcards from the LLM output and stores them.
7. System notifies the user that generation is complete.
8. User views the generated flashcards.

## Alternate Flows

- **A1 — No questions selected**: If the user attempts to start generation without selecting any question, the system blocks the action and prompts the user to select at least one question.
- **A2 — Generation failure**: If the LLM call fails or times out, the system shows an error and allows the user to retry generation.

## Postconditions

- A set of flashcards is stored, linked to the exam attempt and the selected questions.
- Flashcards are available for later review.

## Use Case Diagram

```mermaid
graph LR
    User((User))

    User --> UC1[View Exam Result]
    User --> UC2[Select Questions]
    User --> UC3[Generate Memo]
    User --> UC4[View Flashcards]

    UC1 -.-> UC2
    UC2 -.-> UC3
    UC3 -.-> UC4
```

## Flow Diagram

```mermaid
flowchart TD
    A[View exam result] --> B[Select specific questions]
    B --> C{At least one question selected?}
    C -- No --> B
    C -- Yes --> D[Start memo generation]
    D --> E[System sends selected questions to LLM]
    E --> F[LLM summarizes & analyzes knowledge]
    F --> G[System generates flashcards]
    G --> H[Notify user: generation complete]
    H --> I[User views flashcards]
```

## Sequence Diagram

```mermaid
sequenceDiagram
    actor User
    participant System
    participant LLM

    User->>System: View exam result
    System-->>User: Result + question list
    User->>System: Select questions
    User->>System: Start memo generation
    System->>LLM: Selected questions (summarize & analyze)
    LLM-->>System: Summary / key knowledge points
    System->>System: Generate flashcards
    System-->>User: Notify generation complete
    User->>System: View flashcards
    System-->>User: Flashcards
```
