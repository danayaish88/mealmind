// Response shapes of the Django API (backend/api/views.py). Keep in sync by hand.

export interface HealthResponse {
  status: 'ok'
  database: 'ok' | 'unavailable'
}

export interface MeResponse {
  /** Supabase user id */
  id: string
  email: string
}
