import { useFocusEffect } from 'expo-router'
import { useCallback, useRef, useState } from 'react'
import { apiFetch } from './api'
import type { Ingredient, SavedRecipe } from './types'

type State =
  | { status: 'loading' }
  | { status: 'error' }
  /** The cook hasn't saved this recipe (or it doesn't exist): a 404. */
  | { status: 'missing' }
  | { status: 'ready'; recipe: SavedRecipe }

// One of the signed-in cook's saved recipes. `reload` is for pull to refresh,
// e.g. while a recipe saved from a link is still being read; on a failed
// reload the recipe already shown stays put.
export function useRecipe(id: string | undefined) {
  const [state, setState] = useState<State>({ status: 'loading' })
  const [refreshing, setRefreshing] = useState(false)
  // Recipe ids are whole numbers; anything else can't be one of the cook's.
  const valid = !!id && /^\d+$/.test(id)
  // Ignore a response that arrives after a newer request was made.
  const latest = useRef(0)

  const load = useCallback(
    async (isRefresh: boolean) => {
      if (!valid) return
      const request = ++latest.current
      if (isRefresh) setRefreshing(true)
      let next: State
      try {
        const response = await apiFetch(`/api/me/recipes/${id}/`)
        const body: unknown = await response.json().catch(() => null)
        if (__DEV__) console.log('[recipe]', response.status, body)
        next =
          response.status === 404
            ? { status: 'missing' }
            : response.ok && body && typeof body === 'object'
              ? { status: 'ready', recipe: body as SavedRecipe }
              : { status: 'error' }
      } catch (error) {
        if (__DEV__) console.log('[recipe] request failed', error)
        next = { status: 'error' }
      }
      if (request !== latest.current) return
      setRefreshing(false)
      setState((prev) => (next.status === 'error' && prev.status === 'ready' ? prev : next))
    },
    [id, valid],
  )

  // Fetched each time the screen comes into view, like Home's list.
  useFocusEffect(
    useCallback(() => {
      load(false)
    }, [load]),
  )

  const reload = useCallback(() => load(true), [load])

  // Mark or unmark the recipe as a favourite. The heart changes at once and
  // flips back if the request fails. Throws if it fails.
  const setFavorite = useCallback(
    async (favorite: boolean) => {
      const apply = (value: boolean) =>
        setState((prev) => (prev.status === 'ready' ? { ...prev, recipe: { ...prev.recipe, favorite: value } } : prev))
      apply(favorite)
      try {
        const response = await apiFetch(`/api/me/recipes/${id}/favorite/`, { method: favorite ? 'PUT' : 'DELETE' })
        if (__DEV__) console.log('[favorite]', response.status)
        if (!response.ok) throw new Error(`Favouriting the recipe failed with ${response.status}`)
      } catch (error) {
        apply(!favorite)
        throw error
      }
    },
    [id],
  )

  if (!valid) return { status: 'missing' as const, refreshing: false, reload, setFavorite }
  return { ...state, refreshing, reload, setFavorite }
}

const FRACTIONS: [number, string][] = [
  [0.125, '⅛'],
  [0.25, '¼'],
  [1 / 3, '⅓'],
  [0.5, '½'],
  [2 / 3, '⅔'],
  [0.75, '¾'],
]

// 2 → "2", 0.5 → "½", 1.5 → "1½", 1.2 → "1.2".
function formatAmount(n: number): string {
  const whole = Math.floor(n)
  const part = n - whole
  if (part < 0.01) return String(whole)
  const fraction = FRACTIONS.find(([value]) => Math.abs(value - part) < 0.02)?.[1]
  if (fraction) return whole === 0 ? fraction : `${whole}${fraction}`
  return String(Math.round(n * 100) / 100)
}

// "250 g", "2–3 tbsp", "8", or "" when the caption gives no amount ("salt to taste").
export function ingredientQuantity({ amount, amount_max, unit }: Ingredient): string {
  if (amount === null) return unit
  const value =
    amount_max != null && amount_max !== amount
      ? `${formatAmount(amount)}–${formatAmount(amount_max)}`
      : formatAmount(amount)
  return unit ? `${value} ${unit}` : value
}

export interface PartGroup<T> {
  /** The part's heading, e.g. "Sauce"; "" for items with no part */
  part: string
  /** The group's items, each with its index in the whole list */
  items: { item: T; index: number }[]
}

// Groups runs of ingredients or steps that share a part ("Sauce", "Chicken"),
// keeping the caption's order. A recipe with no parts is one group with part "".
export function groupByPart<T extends { part: string }>(items: readonly T[]): PartGroup<T>[] {
  const groups: PartGroup<T>[] = []
  items.forEach((item, index) => {
    const { part } = item
    const last = groups[groups.length - 1]
    if (last && last.part === part) last.items.push({ item, index })
    else groups.push({ part, items: [{ item, index }] })
  })
  return groups
}
