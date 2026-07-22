import { apiFetch, bootstrapSession, getAccessToken, setAccessToken } from './api'

export interface LoginCredentials {
  username: string
  password: string
}

interface AccessTokenData {
  access_token: string
}

// `user.username` is the only credential column the backend has — there's no `/me`
// endpoint, so this is the only place the display name comes from. It's lost on a
// cookie-restored session (page refresh), which falls back to `getUsername() == null`.
let currentUsername: string | null = null

export async function login(credentials: LoginCredentials): Promise<void> {
  const response = await apiFetch<{ data: AccessTokenData }>('/auth/login', {
    method: 'POST',
    body: JSON.stringify(credentials),
  })
  setAccessToken(response.data.access_token)
  currentUsername = credentials.username
}

export async function logout(): Promise<void> {
  try {
    await apiFetch('/auth/logout', { method: 'POST' })
  } finally {
    setAccessToken(null)
    currentUsername = null
  }
}

// Call once on app startup to recover a session from the refresh cookie.
export async function restoreSession(): Promise<boolean> {
  const token = await bootstrapSession()
  return token !== null
}

export function isAuthenticated(): boolean {
  return getAccessToken() !== null
}

export function getUsername(): string | null {
  return currentUsername
}
