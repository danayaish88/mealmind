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

/** One item of GET /api/me/recipes/ (newest save first), GET /api/me/recipes/<id>/ and the 201 response of POST /api/me/recipes/. */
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
  /** Caption of the post at `url`. Read in the background after POST, so "" at first (and if it couldn't be read). */
  caption: string
  /** Parsed from `caption` by Groq after the caption is read, so [] at first (and if it couldn't be parsed). */
  ingredients: Ingredient[]
  /** Parsed from `caption`, in order; [] at first */
  steps: string[]
  /** How many people it feeds, if the caption says; null otherwise */
  servings: number | null
  /** ISO 8601 */
  saved_at: string
}

/** One ingredient parsed from a caption, e.g. { name: "rice", amount: 2, unit: "cups" }. */
export interface Ingredient {
  name: string
  /** null when the caption gives none ("salt to taste") */
  amount: number | null
  /** "" when there's no unit ("2 eggs") */
  unit: string
}

/** Body of POST /api/me/recipes/. The new recipe is saved for the cook. */
export interface NewRecipe {
  name: string
  tag: string
  minutes: number
  difficulty: SavedRecipe['difficulty']
  url?: string
}
