import { supabase } from './supabase'

// The Django API as the phone sees it (see mobile/.env.example).
export const API_URL = (process.env.EXPO_PUBLIC_API_URL ?? 'http://localhost:8000').replace(/\/$/, '')

// fetch() for the Django API that sends the signed-in user's access token.
// `path` starts with /api/ and keeps Django's trailing slash, e.g. '/api/me/'.
// getSession() refreshes the token first if it has expired.
export async function apiFetch(path: string, options: RequestInit = {}): Promise<Response> {
  const headers = new Headers(options.headers)
  if (supabase) {
    const { data } = await supabase.auth.getSession()
    if (data.session) {
      headers.set('Authorization', `Bearer ${data.session.access_token}`)
    }
  }
  return fetch(`${API_URL}${path}`, { ...options, headers })
}
