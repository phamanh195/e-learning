# API Integration — Auth (Login, Refresh, Logout)

Screen: [SCR_USER_LOGIN](../screens/SCR_USER_LOGIN.md) for login itself. Refresh and logout are
also used by [SCR_APP_FRAME](../screens/SCR_APP_FRAME.md) (the app shell wrapping every
authenticated screen) to keep a session alive and to log out — bundled into this single auth doc
rather than split across screens, since all three are the same concern.
See [CONVENTIONS.md](CONVENTIONS.md) for response/error shapes and status codes.

## Use cases

- **Login** — submit email + password, get an `access_token` (in the response body) + a `session`
  (set by the server as an HttpOnly cookie).
- **Refresh** — browser sends the session cookie automatically; server returns a new
  `access_token` without re-entering credentials.
- **Logout** — server revokes the session and clears the cookie.

The session is never read or stored by client code — it's an HttpOnly cookie, invisible to
JavaScript, sent automatically by the browser on every request to the API's origin (client fetch
calls must set `credentials: "include"`). Only `access_token` is handled by the client, kept in
memory and attached as `Authorization: Bearer <access_token>` on subsequent requests.

```mermaid
sequenceDiagram
    participant Client
    participant Server

    Note over Client: Login
    Client->>Server: POST /api/auth/login {email, password}
    Server-->>Client: "200 {data: {access_token}} + Set-Cookie session (HttpOnly)"

    Note over Client: Refresh (access_token expired or about to expire)
    Client->>Server: POST /api/auth/refresh (cookie sent automatically)
    Server-->>Client: 200 {data: {access_token}}

    Note over Client: Logout
    Client->>Server: POST /api/auth/logout (cookie sent automatically)
    Server-->>Client: "204 + Set-Cookie session cleared (Max-Age=0)"
```

## `POST /api/auth/login`

**Request**

```json
{ "email": "jane@example.com", "password": "hunter2" }
```

**Response `200`**

```json
{ "data": { "access_token": "eyJhbGciOiJIUzI1NiIs..." } }
```

Also sets `Set-Cookie: session=<opaque value>; HttpOnly; Secure; SameSite=Lax; Path=/api/auth`.

**Errors**: `401` `invalid_credentials` — email/password don't match.

## `POST /api/auth/refresh`

**Request**: no body — session cookie is sent automatically by the browser.

**Response `200`**

```json
{ "data": { "access_token": "eyJhbGciOiJIUzI1NiIs..." } }
```

**Errors**: `401` `invalid_session` — cookie missing, expired, or already revoked. Client discards
the in-memory `access_token` and redirects to [SCR_USER_LOGIN](../screens/SCR_USER_LOGIN.md).

## `POST /api/auth/logout`

**Request**: no body — session cookie is sent automatically by the browser.

**Response**: `204 No Content` — session is revoked server-side and the cookie is cleared via
`Set-Cookie: session=; Max-Age=0`. Client discards the in-memory `access_token` and redirects to
[SCR_USER_LOGIN](../screens/SCR_USER_LOGIN.md) regardless of response.

**Errors**: none beyond the standard `401` if the session is already invalid.
