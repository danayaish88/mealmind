import { supabase } from './supabase.ts'

// fetch() for the Django API that sends the signed-in user's access token.
// getSession() refreshes the token first if it has expired.
export async function apiFetch(path: string, options: RequestInit = {}): Promise<Response> {
  const headers = new Headers(options.headers)
  if (supabase) {
    const { data } = await supabase.auth.getSession()
    if (data.session) {
      headers.set('Authorization', `Bearer ${data.session.access_token}`)
    }
  }
  return fetch(path, { ...options, headers })
}
