# SCR_USER_LOGIN

## Purpose

Let the user log into the system using their email and password.

## Entry Points

- Direct navigation to the login URL.
- Redirect from a protected page when the user is not authenticated.

## Fields

| Field    | Type     | Required | Notes                     |
|----------|----------|----------|----------------------------|
| Email    | text     | Yes      | —                          |
| Password | password | Yes      | Masked input               |

## Actions

- **Login** — submits email and password.

## Validation & Errors

- Invalid email/password errors are shown at a single shared position (below the Password field, above the Login button) — not per-field — since the same generic message (e.g. "Invalid email or password") applies to both cases and the system does not reveal which field was wrong.
- Empty required field(s) show their own inline "required" message directly below that field on submit.

## Main Flow

1. User opens the login screen.
2. User enters email and password.
3. User submits the form.
4. System validates credentials.
5. On success, system redirects the user to the Dashboard.

## Alternate Flows

- **A1 — Invalid credentials**: If the email/password combination is invalid, the system shows the generic inline error message and keeps the user on the login screen.
- **A2 — Missing field(s)**: If email or password is empty on submit, the system shows an inline required-field error and does not submit.

## Postconditions

- User has an authenticated session.
- User is on the Dashboard screen.

## Wireframe (simple)

```
+--------------------------------------+
|              Login                   |
|                                      |
|  Email                               |
|  [_______________________________]   |
|                                      |
|  Password                            |
|  [_______________________________]   |
|                                      |
|  [shared error message: email/pw]    |
|                                      |
|              [ Login ]               |
+--------------------------------------+
```

## Flow Diagram

```mermaid
flowchart TD
    A[Open login screen] --> B[Enter email & password]
    B --> C[Submit]
    C --> D{Fields present?}
    D -- No --> E[Show inline required error]
    E --> B
    D -- Yes --> F{Credentials valid?}
    F -- No --> G[Show generic inline error]
    G --> B
    F -- Yes --> H[Redirect to Dashboard]
```
