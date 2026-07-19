# API Integration Conventions

Baseline response shapes for every endpoint in [docs/api_integrations/](.). Individual API docs
should follow this instead of restating it.

## Success responses (`2xx` — `200`, `201`, ...)

**Detail** (single resource):

```json
{ "data": { ... } }
```

**List** (paginated collection):

```json
{
  "data": [ ... ],
  "metadata": {
    "page": 1,
    "page_size": 20,
    "total_items": 132,
    "total_pages": 7
  }
}
```

## Error responses (`4xx`/`5xx` — `400`, `401`, ...)

**Generic error** (auth, not found, permission, server error, etc.):

```json
{
  "code": "invalid_credentials",
  "msg": "Email or password is incorrect",
  "detail": null
}
```

**Form validation error** — `detail` maps each invalid field to its list of error messages:

```json
{
  "code": "validation_error",
  "msg": "Validation failed",
  "detail": {
    "email": ["This field is required"],
    "password": ["Must be at least 8 characters"]
  }
}
```

Errors that aren't tied to one specific field go under the fixed key `non_field_errors`:

```json
{
  "code": "validation_error",
  "msg": "Validation failed",
  "detail": {
    "non_field_errors": ["Start date must be before end date"]
  }
}
```

## Common status codes

| Code | Meaning | When |
|---|---|---|
| 200 | OK | Successful `GET`/`PUT`/`PATCH`/`DELETE` returning a body |
| 201 | Created | Successful `POST` that creates a resource |
| 204 | No Content | Successful request with no response body (e.g. logout) |
| 400 | Bad Request | Malformed request (bad JSON, wrong types) |
| 401 | Unauthorized | Missing, invalid, or expired auth token |
| 403 | Forbidden | Authenticated but not allowed to access the resource |
| 404 | Not Found | Resource doesn't exist (or, per ownership rules, belongs to another user) |
| 409 | Conflict | Request conflicts with current state (e.g. duplicate unique field) |
| 422 | Unprocessable Entity | Form validation error — use `detail` shape above |
| 429 | Too Many Requests | Rate limit / lockout |
| 500 | Internal Server Error | Unhandled server error |

Use `422` (not `400`) specifically for form validation errors, so the frontend can reliably
detect "render field errors from `detail`" vs. other `4xx` cases.

## Where validation happens

- **Type/format checks and rules that don't need the database** (required, min/max length, email
  format, value ranges, cross-field rules like "start date before end date") — validated on
  **both** sides. Frontend does it for instant feedback; backend repeats it because it can't trust
  the client. Both use the same field names and the same error shape above, so the backend error
  can be dropped straight into the same UI slot the frontend check would have used.
- **Rules that require the database** (e.g. email already registered, referenced ID exists) —
  validated **only** on the backend. The frontend never re-implements these; it just renders
  whatever `detail` the backend returns, using the same `{field: [messages]}` / `non_field_errors`
  shape as above (e.g. `{"email": ["This email is already registered"]}`).
