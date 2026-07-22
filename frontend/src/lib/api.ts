const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? '/api'

export class ApiError extends Error {
  status: number
  code: string
  detail: Record<string, string[]> | null

  constructor(status: number, code: string, msg: string, detail: Record<string, string[]> | null) {
    super(msg)
    this.status = status
    this.code = code
    this.detail = detail
  }
}

// Kept in memory only (never localStorage) — the refresh token is the HttpOnly
// session cookie; this is just the short-lived bearer token attached to requests.
let accessToken: string | null = null

export function setAccessToken(token: string | null) {
  accessToken = token
}

export function getAccessToken(): string | null {
  return accessToken
}

async function rawFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    credentials: 'include',
    ...init,
    headers: { 'Content-Type': 'application/json', ...init?.headers },
  })

  if (!response.ok) {
    const body = await response.json().catch(() => null)
    throw new ApiError(
      response.status,
      body?.code ?? 'unknown_error',
      body?.msg ?? 'Request failed',
      body?.detail ?? null,
    )
  }

  if (response.status === 204) return undefined as T
  return response.json() as Promise<T>
}

// Coalesces concurrent 401s into a single refresh call instead of one per request.
let refreshPromise: Promise<string | null> | null = null

function refreshAccessToken(): Promise<string | null> {
  if (!refreshPromise) {
    refreshPromise = rawFetch<{ data: { access_token: string } }>('/auth/refresh', { method: 'POST' })
      .then((response) => {
        accessToken = response.data.access_token
        return accessToken
      })
      .catch(() => {
        accessToken = null
        return null
      })
      .finally(() => {
        refreshPromise = null
      })
  }
  return refreshPromise
}

// Resolves once with the current session's access token (or null if there isn't one) —
// call on app startup so a page refresh can pick the session back up from the cookie.
export function bootstrapSession(): Promise<string | null> {
  return refreshAccessToken()
}

const NO_RETRY_PATHS = ['/auth/login', '/auth/refresh', '/auth/logout']

export async function apiFetch<T>(path: string, init?: RequestInit, retry = true): Promise<T> {
  const headers: Record<string, string> = { ...(init?.headers as Record<string, string> | undefined) }
  if (accessToken) headers.Authorization = `Bearer ${accessToken}`

  try {
    return await rawFetch<T>(path, { ...init, headers })
  } catch (error) {
    if (error instanceof ApiError && error.status === 401 && retry && !NO_RETRY_PATHS.includes(path)) {
      const refreshedToken = await refreshAccessToken()
      if (refreshedToken) {
        return apiFetch<T>(path, init, false)
      }
    }
    throw error
  }
}
