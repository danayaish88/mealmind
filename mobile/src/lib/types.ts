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

/** One item of GET /api/me/saved-recipes/ (newest save first). */
export interface SavedRecipe {
  /** Recipe id */
  id: number
  name: string
  /** Filter label, e.g. "Chicken" */
  tag: string
  /** Total time in minutes */
  minutes: number
  difficulty: 'easy' | 'medium' | 'hard'
  /** Where the recipe came from, e.g. a TikTok or Instagram post; "" if unknown */
  url: string
  /** ISO 8601 */
  saved_at: string
}
