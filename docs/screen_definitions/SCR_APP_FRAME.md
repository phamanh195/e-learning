# SCR_APP_FRAME

## Purpose

Common web app shell used by every authenticated screen: a collapsible left navigation with user actions, and a header showing the current page path with contextual back navigation. This is a layout/chrome definition, not a standalone routed screen — other screens (e.g. [SCR_USER_EXAM_LIST.md](SCR_USER_EXAM_LIST.md), [SCR_USER_ATTEMPT_HISTORY.md](SCR_USER_ATTEMPT_HISTORY.md)) render inside its content area.

## Entry Points

- Wraps all screens reachable after [SCR_USER_LOGIN.md](SCR_USER_LOGIN.md).

## Layout

- **App shell fills the viewport**: the frame (nav + header + content) occupies the full browser window height and width, edge to edge, with no outer page scrollbar. Only the content area scrolls independently when a screen's content overflows.
- **Left navigation** (collapsible):
  - Nav items: Exam Library, Attempt History.
  - Collapse/expand toggle changes nav to icon-only mode; state persists across navigation (not necessarily across sessions).
  - Bottom of navigation: user info block (avatar/initial + user name).
- **Header** (top of content area, not sticky by default):
  - Back button, left-aligned at the start of the header, shown only when the current screen is a level-2 (detail/child) screen; clicking it returns to the level-1 (root) screen it belongs to, not browser history.
  - Breadcrumb-style page path, immediately to the right of the back button, e.g. `Attempt History > Attempt Detail`.
- **Content area**: renders the active screen.

## Fields / Elements

| Element              | Notes                                                                 |
|-----------------------|------------------------------------------------------------------------|
| Nav item: Exam Library | Links to [SCR_USER_EXAM_LIST.md](SCR_USER_EXAM_LIST.md)              |
| Nav item: Attempt History | Links to [SCR_USER_ATTEMPT_HISTORY.md](SCR_USER_ATTEMPT_HISTORY.md) |
| User name             | Current logged-in user's display name                                 |
| Back button           | Left-aligned, before the page path; only rendered on level-2 screens. Some level-2 screens (e.g. Exam Taking) render their own back button here instead of the default one, when they need custom confirm-before-leaving behavior. |
| Page path             | Current screen's breadcrumb, immediately right of the back button, e.g. `Attempt History` or `Attempt History > Attempt Detail` |

## Actions

- **Toggle navigation** — collapses/expands the left nav.
- **Select nav item** — navigates to the corresponding root screen (level 1).
- **Click user info** — opens a small action menu.
  - **Logout** — ends the session and redirects to [SCR_USER_LOGIN.md](SCR_USER_LOGIN.md).
- **Click back button** — navigates from a level-2 screen back to its level-1 parent.

## Screen Levels

- **Level 1 (root)**: screens directly reachable from the left nav (e.g. Exam Library, Attempt History). No back button.
- **Level 2 (detail)**: screens reached by drilling into a level-1 screen (e.g. Attempt Detail, reached from Attempt History). Shows back button and a two-part page path (`Root > Detail`).

## Main Flow

1. User is authenticated and lands on a root screen inside the app frame.
2. Left nav shows Exam Library and Attempt History, with user name pinned at the bottom.
3. Header shows the current page path with no back button (level 1).
4. User optionally collapses the nav to icon-only mode.
5. User navigates to a detail screen (level 2):
   - Header updates to `Root > Detail` and a back button appears.
6. User clicks back — system returns to the level-1 root screen.
7. User clicks user info — action menu opens with Logout.
8. User clicks Logout — system ends the session and redirects to login.

## Alternate Flows

- **A1 — Collapsed nav**: Nav items render as icons only; user info block shows avatar only (name hidden until expanded or hovered).
- **A2 — Deep navigation from a card action**: If a level-1 screen links directly into another level-1 screen's filtered view (e.g. Exam Library "View history" → Attempt History), the target is still treated as level 1 (no back button), since it is a root screen with pre-applied filters, not a child detail screen.

## Postconditions

- None (chrome persists across navigation); logout clears the session.

## Wireframe (simple)

```
+------------+----------------------------------------------------+
| [<] Toggle | [<- Back] Attempt History > Attempt Detail          |
|------------|----------------------------------------------------|
| Exam       |                                                    |
|  Library   |                                                    |
| Attempt    |                                                    |
|  History   |                (screen content)                   |
|            |                                                    |
|            |                                                    |
|            |                                                    |
|------------|                                                    |
| (o) Jane D.|                                                    |
+------------+----------------------------------------------------+

  Click "Jane D." -->
+------------+
| (o) Jane D.|
|  [Logout]  |
+------------+
```

## Flow Diagram

```mermaid
flowchart TD
    A[Authenticated user in app frame] --> B[Left nav: Exam Library, Attempt History + user info]
    B --> C{User action}
    C -- Toggle nav --> D[Collapse/expand to icon-only]
    D --> B
    C -- Select nav item --> E[Navigate to level-1 root screen]
    E --> F[Header: page path, no back button]
    F --> G{Drill into detail?}
    G -- Yes --> H[Navigate to level-2 screen]
    H --> I[Header: Root > Detail + back button]
    I --> J{Click back?}
    J -- Yes --> E
    C -- Click user info --> K[Open action menu]
    K --> L{Logout?}
    L -- Yes --> M[End session, redirect to login]
```

## Sequence Diagram

```mermaid
sequenceDiagram
    actor User
    participant System

    User->>System: Load authenticated screen
    System-->>User: App frame (nav + header + content)
    opt Toggle nav
        User->>System: Click collapse/expand
        System-->>User: Nav in icon-only or full mode
    end
    opt Navigate to detail (level 2)
        User->>System: Drill into detail screen
        System-->>User: Header shows "Root > Detail" + back button
        User->>System: Click back
        System-->>User: Return to level-1 root screen
    end
    opt Logout
        User->>System: Click user info -> Logout
        System-->>User: Session ended, redirect to login
    end
```
