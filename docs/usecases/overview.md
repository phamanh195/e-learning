# Use Case Overview

This document defines the system's roles and the primary actions each role can perform.

This system helps users practice for the TOEIC exam by taking mock exams.

## Roles

- **User** — takes mock TOEIC exams and reviews results/learning materials generated from them.

## Use Cases by Role

### User

1. **UC_USER_TAKE_EXAM** — Browse mock exams grouped by book, take an exam under a countdown timer, and view the result with its explanation. See [UC_USER_TAKE_EXAM.md](UC_USER_TAKE_EXAM.md).
2. **UC_USER_VIEW_MEMO** — From an exam result, select questions and generate flashcards (via LLM) summarizing key knowledge points. See [UC_USER_VIEW_MEMO.md](UC_USER_VIEW_MEMO.md).
3. **UC_USER_VIEW_ATTEMPT_HISTORY** — View completed exam attempts, then drill into an attempt's result detail or its flashcards. See [UC_USER_VIEW_ATTEMPT_HISTORY.md](UC_USER_VIEW_ATTEMPT_HISTORY.md).

## Use Case Diagram

```mermaid
graph LR
    User((User))

    User --> UC1[Take Exam]
    User --> UC2[View Memo]
    User --> UC3[View Attempt History]

    UC1 -.-> UC2
    UC1 -.-> UC3
```
