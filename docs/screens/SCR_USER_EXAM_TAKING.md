# SCR_USER_EXAM_TAKING

## Purpose

Let the user prepare for, take, submit, and review a mock exam — timed question answering with a
side-by-side view of the original book page (as PDF), followed by a scored result and a
correct/incorrect answer review.

Single screen/route with four modes. The sticky header and two-pane body persist across modes;
only their content and available actions change.

| Mode | Entered via | Timer | Header count | Header actions |
|------|-------------|-------|---------------|-----------------|
| **Prepare** | "Take exam" from [SCR_USER_EXAM_LIST](SCR_USER_EXAM_LIST.md) | Shown, not counting | Hidden | Back |
| **In Progress** | "Start" in Prepare mode | Counting down | Completed / Total | Pause, Submit, Cancel, Back |
| **In Progress — Paused** | "Pause" in In Progress mode | Stopped (frozen, not reset) | Completed / Total | Resume, Cancel, Back (Submit hidden) |
| **Result** (modal, overlays In Progress) | "Submit" confirmed, or timeout | Stopped, hidden | Completed / Total | — (modal only) |
| **Review** | "Close" on Result modal | Hidden | Correct / Total | Back |

## Entry Points

- "Take exam" action on an exam card in [SCR_USER_EXAM_LIST](SCR_USER_EXAM_LIST.md) → Prepare mode.
- "View result" from [SCR_USER_VIEW_ATTEMPT_HISTORY](SCR_USER_VIEW_ATTEMPT_HISTORY.md) for a completed attempt → Review mode directly (no Prepare/In Progress).

## Layout

- **Sticky header** (all modes): exam name/book info, countdown timer, completed/correct counter, action buttons.
- **Body**, two-pane, below the header:
  - **Left pane** — current question and its answer choices.
  - **Splitter** — thin vertical drag handle between the two panes; adjusts their relative widths (In Progress and Review modes only).
  - **Right pane** — PDF preview of the original book page(s) the question(s) came from.
- In Prepare mode the body instead shows an exam summary (question count, duration, instructions) and a "Start" call to action; the two-pane question/PDF layout (and its splitter) only appears once the exam is started.

## Fields / Elements

### Header

| Element | Prepare | In Progress | In Progress — Paused | Review |
|---|---|---|---|---|
| Exam name / book title | Shown | Shown | Shown | Shown |
| Countdown timer | Shown, static (full duration, not counting) | Shown, counting down | Shown, frozen at pause time | Hidden |
| Progress counter | Hidden | "Completed X / Y" (answered vs. total, not correctness) | "Completed X / Y" | "Correct X / Y" + TOEIC Reading scaled score |
| Pause button | Hidden | Shown | Hidden (replaced by Resume) | Hidden |
| Resume button | Hidden | Hidden | Shown | Hidden |
| Submit button | Hidden | Shown | Hidden | Hidden |
| Cancel button | Hidden | Shown | Shown | Hidden |
| Back button | Shown | Shown (same confirm-modal behavior as Cancel) | Shown (same confirm-modal behavior as Cancel) | Shown |

The progress counter changes label and meaning between In Progress ("Completed") and Review
("Correct") — see [Design note on the counter switch](#design-note-progress-counter-switch) for
how the UI distinguishes the two so users don't misread a post-submit score as an in-progress
completion count.

### Left pane — Question

| Element | Notes |
|---|---|
| Question number / total | e.g. "Question 12 / 100" |
| Question text | |
| Answer choices | Selectable (radio/single-select per question) |
| Selected state | Highlighted while In Progress; neutral until chosen |
| Correct/incorrect highlight | Review mode only — see below |
| Explanation | Review mode only — shown below each choice |

### Splitter

| Element | Notes |
|---|---|
| Drag handle | Thin vertical bar between the left (question) and right (PDF preview) panes |
| Drag to resize | Dragging left/right adjusts the width split between the two panes; both panes resize live as the user drags |
| Min preview width | Right pane (PDF preview) cannot be dragged narrower than 50% of the total body width — the splitter stops at that point |
| Scale-out preview | Dragging toward the left pane grows the preview beyond 50%, up to a max that keeps the left pane usable (question text/choices remain legible) |
| Persistence | Chosen split ratio persists across questions within the same attempt (not reset per question) |

### Right pane — Book PDF preview

| Element | Notes |
|---|---|
| PDF page render | The original book page(s) tied to the visible question(s) |
| Scroll | Scrolling the PDF to a page bound to a different question set updates the left pane's active question accordingly |

### Paused State (In Progress only)

| Element | Notes |
|---|---|
| Timer | Stops counting down; frozen at the remaining time, not reset — resumes from the same value |
| Exam body (both panes) | Blurred and disabled — question text, choices, and PDF preview are not interactable (no selecting answers, no scrolling/dragging the PDF, no dragging the splitter) |
| Overlay | A "Paused" indicator/overlay sits above the blurred body with the Resume affordance |
| Header | Stays fully visible/sharp (not blurred) so Resume/Cancel/Back remain reachable |
| Answers already selected | Preserved as-is; pausing does not discard progress |

## Actions

- **Start** (Prepare mode) — begins the exam: starts the countdown timer, switches header/body into In Progress mode.
- **Select answer** (In Progress) — records/updates the user's choice for a question; updates the completed counter.
- **Scroll PDF preview** (In Progress) — navigating to a different book page in the right pane syncs the left pane to the question(s) tied to that page.
- **Drag splitter** (In Progress, Review) — resizes the question pane vs. PDF preview pane; preview pane cannot shrink below 50% of the body width.
- **Pause** (In Progress) — stops the countdown timer and blurs/disables the exam body (both panes); switches to Paused state. No confirm modal — non-destructive and immediately reversible.
- **Resume** (In Progress — Paused) — un-blurs and re-enables the exam body, resumes the countdown timer from the frozen value.
- **Submit** (In Progress) — opens a confirm modal; on confirm, stops the timer, grades the exam, and opens the Result modal. Not available while paused (resume first).
- **Cancel** (In Progress, In Progress — Paused) — opens a confirm modal; on confirm, discards the in-progress attempt and returns to [SCR_USER_EXAM_LIST](SCR_USER_EXAM_LIST.md).
- **Back** (Prepare) — returns to [SCR_USER_EXAM_LIST](SCR_USER_EXAM_LIST.md) directly (no confirm modal — nothing to lose yet).
- **Back** (In Progress, In Progress — Paused) — same confirm-modal behavior as Cancel.
- **Back** (Review) — returns to [SCR_USER_VIEW_ATTEMPT_HISTORY](SCR_USER_VIEW_ATTEMPT_HISTORY.md); no confirm modal (attempt is already submitted, nothing to lose).
- **Close** (Result modal) — dismisses the modal and switches the screen into Review mode.

## Confirm Modals

| Trigger | Message intent | Confirm action | Dismiss action |
|---|---|---|---|
| Submit | Warn that submitting ends the attempt and grades current answers (including unanswered questions) | Proceed to grading → Result modal | Return to In Progress, no change |
| Cancel | Warn that leaving now discards the current attempt | Discard attempt → [SCR_USER_EXAM_LIST](SCR_USER_EXAM_LIST.md) | Return to In Progress, no change |
| Back (In Progress) | Same as Cancel | Same as Cancel | Return to In Progress, no change |

## Result Modal

Shown immediately after grading (manual submit or timeout).

| Element | Notes |
|---|---|
| Score | Correct count / total, and percentage |
| TOEIC Reading score | Scaled score (5–495) derived from the correct count via the standard TOEIC Reading conversion table, shown alongside the raw score/percentage |
| Close action | Dismisses modal, switches screen to Review mode |

## Review Mode — Detail Answers

- Same two-pane layout as In Progress (question + choices on the left, book PDF on the right).
- Each answer choice is highlighted:
  - **Green** — correct choice.
  - **Red** — user's choice, if wrong (a question can show both: user's wrong pick in red, the actual correct choice in green).
- Below the choices, an **explanation** describes why the correct choice is right (and, implicitly, why the others are wrong).
- Header shows "Correct X / Total" plus the TOEIC Reading scaled score, instead of a timer/completed count.
- Only the **Back** action is available; it returns to [SCR_USER_VIEW_ATTEMPT_HISTORY](SCR_USER_VIEW_ATTEMPT_HISTORY.md).

## Design note — progress counter switch

Because "Completed X / Y" (In Progress) and "Correct X / Y" (Review) share the same header
position and X/Y shape, they must be visually distinguishable at a glance so a user skimming the
header doesn't mistake a post-submit score for an in-progress completion tally:

- Explicit label change: "Completed" vs. "Correct".
- Distinct color treatment: neutral/accent color while In Progress; green/red-tinted (or a colored
  ring/icon) in Review to signal "this is a graded result."
- Timer presence is itself a signal — In Progress always shows a running timer next to the
  counter; Review never does.

## Validation & Errors

- Submitting with unanswered questions is allowed; the confirm-modal copy should make clear that unanswered questions are graded as incorrect.
- No other field-level validation (answer selection is optional per question until submit).

## Main Flow

1. User clicks "Take exam" on [SCR_USER_EXAM_LIST](SCR_USER_EXAM_LIST.md); system opens this screen in Prepare mode.
2. Header shows exam info and the static (non-counting) timer; body shows the exam summary and "Start".
3. User clicks "Start"; system starts the countdown timer and switches to In Progress mode.
4. System shows the two-pane layout: current question + choices on the left, the related book PDF page on the right.
5. User selects answers; header's "Completed" counter updates as questions are answered.
6. User scrolls the PDF preview; system syncs the left pane to the question(s) tied to the newly visible page.
6a. User clicks "Pause"; system stops the timer and blurs/disables the exam body until the user clicks "Resume", which re-enables the body and resumes the timer from where it stopped.
7. User clicks "Submit"; system shows a confirm modal.
8. User confirms; system stops the timer, grades the exam, and shows the Result modal (score, percentage, and TOEIC Reading scaled score).
9. User clicks "Close" on the Result modal; system switches to Review mode.
10. Review mode shows each question with correct/incorrect highlighting and explanations; header shows "Correct X / Total".
11. User clicks "Back"; system returns to [SCR_USER_VIEW_ATTEMPT_HISTORY](SCR_USER_VIEW_ATTEMPT_HISTORY.md).

## Alternate Flows

- **A1 — Timeout**: While In Progress (and not paused), if the countdown reaches zero, system auto-submits current answers without a confirm modal, then proceeds as step 8 onward.
- **A5 — Pause/Resume**: User clicks "Pause" at any point while In Progress → timer stops, exam body blurs and becomes non-interactive; user clicks "Resume" → body un-blurs and re-enables, timer resumes from the frozen value. Cancel/Back remain available while paused (same confirm-modal behavior); Submit is unavailable until resumed.
- **A2 — Cancel from In Progress**: User clicks "Cancel" (or "Back") → confirm modal → on confirm, attempt is discarded and system returns to [SCR_USER_EXAM_LIST](SCR_USER_EXAM_LIST.md); on dismiss, user stays In Progress with no change.
- **A3 — Back from Prepare**: User clicks "Back" before starting → system returns directly to [SCR_USER_EXAM_LIST](SCR_USER_EXAM_LIST.md), no confirm modal.
- **A4 — Direct entry to Review**: User opens this screen from attempt history for an already-submitted attempt → system opens directly in Review mode (skips Prepare/In Progress/Result modal).

## Postconditions

- On submit or timeout: an exam attempt is recorded with score and answers (see [UC_USER_TAKE_EXAM](../usecases/UC_USER_TAKE_EXAM.md)), visible later via [SCR_USER_VIEW_ATTEMPT_HISTORY](SCR_USER_VIEW_ATTEMPT_HISTORY.md).
- On cancel: no attempt is recorded.

## Wireframe (simple)

### Prepare mode

```
+----------------------------------------------------+
| TOEIC RC 1000 — Test 1        [ 00:00 static ]      |
| [Back]                                              |
+----------------------------------------------------+
|                                                      |
|            100 questions · 75 minutes               |
|            Instructions...                          |
|                                                      |
|                  [ Start ]                           |
|                                                      |
+----------------------------------------------------+
```

### In Progress mode

```
+----------------------------------------------------+
| TOEIC RC 1000 — Test 1   Completed 12/100  [45:12]  |
| [Pause] [Submit] [Cancel] [Back]                     |
+----------------------------------------------------+
|  Q12. ...question text...   ||   [ PDF page render ]|
|  ( ) Choice A                ||   [ of book, scroll ]|
|  (o) Choice B                ||   [ to change page  ]|
|  ( ) Choice C                ||   [                 ]|
|  ( ) Choice D                ||   [                 ]|
|                               ^-- splitter (drag to  |
|                                   resize; preview >= |
|                                   50% of body width) |
+----------------------------------------------------+
```

### In Progress mode — Paused

```
+----------------------------------------------------+
| TOEIC RC 1000 — Test 1   Completed 12/100  [45:12]  |
| [Resume] [Cancel] [Back]                             |
+----------------------------------------------------+
|  ░░░░░░░░░░░░░░░░░░░░░░░░░ || ░░░░░░░░░░░░░░░░░░░░░░ |
|  ░░ (blurred, disabled) ░░ || ░░ (blurred, disabled) |
|  ░░░░░░░░░░░░░░░░░░░░░░░░░ || ░░░░░░░░░░░░░░░░░░░░░░ |
|              [  ⏸  Paused — click Resume to continue ]|
+----------------------------------------------------+
```

### Result modal (overlay on In Progress)

```
        +--------------------------------+
        |          Exam Result           |
        |                                |
        |     Score: 82 / 100 (82%)      |
        |     TOEIC Reading: 460         |
        |                                |
        |            [ Close ]           |
        +--------------------------------+
```

### Review mode

```
+----------------------------------------------------+
| TOEIC RC 1000 — Test 1   Correct 82/100  RC: 460    |
| [Back]                                               |
+----------------------------------------------------+
|  Q12. ...question text...   ||   [ PDF page render ]|
|  ( ) Choice A                ||   [ of book, scroll ]|
|  [x] Choice B  (red)         ||   [ to change page  ]|
|  [v] Choice C  (green)       ||   [                 ]|
|  ( ) Choice D                ||   [                 ]|
|  Explanation: ...why C is    ||                       |
|  correct and B is wrong...   ||                       |
+----------------------------------------------------+
```

## Flow Diagram

```mermaid
flowchart TD
    A[Open screen: Prepare mode] --> B[Show static timer, exam summary, Start]
    B --> C[User clicks Start]
    C --> D[Timer starts counting, switch to In Progress]
    D --> E[Show question + choices, PDF preview]
    E --> M{Timer reaches zero?}
    M -- Yes --> J[Stop timer, grade exam]
    M -- No --> F{User action}
    F -- Select answer --> G[Update completed counter]
    G --> E
    F -- Scroll PDF --> H[Sync left pane to page's question]
    H --> E
    F -- Drag splitter --> T[Resize panes, preview min half width]
    T --> E
    F -- Pause --> U[Stop timer, blur and disable exam body]
    U -- Resume --> E
    F -- Submit --> I[Confirm modal]
    I -- Confirm --> J
    I -- Dismiss --> E
    F -- "Cancel / Back" --> K[Confirm modal]
    K -- Confirm --> L[Discard attempt, go to Exam List]
    K -- Dismiss --> E
    J --> N[Show Result modal: score, percentage, TOEIC Reading scaled score]
    N --> O[User clicks Close]
    O --> P[Switch to Review mode: correct/wrong highlights + explanations]
    P --> Q[Header shows Correct X/Total and TOEIC Reading score]
    Q --> R[User clicks Back]
    R --> S[Go to Attempt History]
```

## Sequence Diagram

```mermaid
sequenceDiagram
    actor User
    participant System

    User->>System: Click "Take exam"
    System-->>User: Prepare mode (static timer, Start)
    User->>System: Click "Start"
    System-->>User: In Progress mode (timer running, Q1 + PDF)

    loop Answering
        User->>System: Select answer
        System-->>User: Update "Completed X/Y"
        opt Scroll PDF preview
            User->>System: Scroll to another page
            System-->>User: Sync left pane to related question
        end
        opt Drag splitter
            User->>System: Drag splitter between panes
            System-->>User: Resize panes (preview clamped to min half width)
        end
        opt Pause / Resume
            User->>System: Click "Pause"
            System-->>User: Stop timer, blur and disable exam body
            User->>System: Click "Resume"
            System-->>User: Un-blur and re-enable body, resume timer
        end
    end

    alt Manual submit
        User->>System: Click "Submit"
        System-->>User: Confirm modal
        User->>System: Confirm
    else Timeout
        System->>System: Auto-submit at 00:00
    end

    System->>System: Stop timer, grade exam
    System-->>User: Result modal (score, percentage, TOEIC Reading scaled score)
    User->>System: Click "Close"
    System-->>User: Review mode (green/red highlights, explanations, "Correct X/Y" + TOEIC Reading score)
    User->>System: Click "Back"
    System-->>User: Redirect to Attempt History
```
