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
  /** "" while a recipe saved from a link is still being read (and if it couldn't be) */
  name: string
  /** Filter label, e.g. "Chicken"; "" until read from the caption */
  tag: string
  /** Total time in minutes; null until read from the caption */
  minutes: number | null
  /** "" until read from the caption */
  difficulty: Difficulty | ''
  /** Where the recipe came from, e.g. a TikTok or Instagram post; "" if unknown */
  url: string
  /** Parsed by Groq from the caption of the post at `url`, which is read in the background after POST, so [] at first (and if it couldn't be parsed). Name, tag, minutes and difficulty are filled in then too, if the cook left them out. */
  ingredients: Ingredient[]
  /** Parsed from the caption, in order; [] at first */
  steps: Step[]
  /** How many people it feeds, if the caption says; null otherwise */
  servings: number | null
  /** ISO 8601 */
  saved_at: string
  /** One of the cook's favourites (the heart). Set with PUT, cleared with DELETE, on /api/me/recipes/<id>/favorite/; both answer with the recipe. */
  favorite: boolean
}

/** One ingredient parsed from a caption, e.g. { name: "rice", amount: 2, unit: "cups" }. */
export interface Ingredient {
  name: string
  /** null when the caption gives none ("salt to taste") */
  amount: number | null
  /** top of a range ("2-3 tbsp" is amount 2, amount_max 3); null otherwise */
  amount_max: number | null
  /** "" when there's no unit ("2 eggs") */
  unit: string
  /** The caption's heading for this ingredient's part of the recipe, e.g. "Sauce"; "" when it has none */
  part: string
}

/** One step parsed from a caption, e.g. { text: "Whisk the sauce.", part: "Sauce" }. */
export interface Step {
  text: string
  /** The caption's heading for this step's part of the recipe, e.g. "Sauce"; "" when it has none */
  part: string
}

export type Difficulty = 'easy' | 'medium' | 'hard'

/**
 * Body of POST /api/me/recipes/. The new recipe is saved for the cook.
 * Give a `url`, a `name`, or both: with just a link, the rest is read from the post's caption.
 */
export interface NewRecipe {
  name?: string
  tag?: string
  minutes?: number
  difficulty?: Difficulty
  url?: string
}
