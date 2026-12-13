import { useFocusEffect } from 'expo-router'
import { useCallback, useRef, useState } from 'react'
import { apiFetch } from './api'
import type { SavedRecipe } from './types'

type State =
  | { status: 'loading' }
  | { status: 'error' }
  | { status: 'ready'; recipes: SavedRecipe[] }

// The signed-in cook's saved recipes, fetched each time the screen comes into
// view so saves made elsewhere show up. `reload` is for pull to refresh; on a
// failed reload the recipes already shown stay put.
export function useSavedRecipes() {
  const [state, setState] = useState<State>({ status: 'loading' })
  const [refreshing, setRefreshing] = useState(false)
  // Ignore a response that arrives after a newer request was made.
  const latest = useRef(0)

  const load = useCallback(async (isRefresh: boolean) => {
    const request = ++latest.current
    if (isRefresh) setRefreshing(true)
    let next: State
    try {
      const response = await apiFetch('/api/me/saved-recipes/')
      const body: unknown = await response.json().catch(() => null)
      if (__DEV__) console.log('[saved-recipes]', response.status, body)
      next =
        response.ok && Array.isArray(body)
          ? { status: 'ready', recipes: body as SavedRecipe[] }
          : { status: 'error' }
    } catch (error) {
      if (__DEV__) console.log('[saved-recipes] request failed', error)
      next = { status: 'error' }
    }
    if (request !== latest.current) return
    setRefreshing(false)
    setState((prev) => (next.status === 'error' && prev.status === 'ready' ? prev : next))
  }, [])

  useFocusEffect(
    useCallback(() => {
      load(false)
    }, [load]),
  )

  const reload = useCallback(() => load(true), [load])

  return { ...state, refreshing, reload }
}

// "40 min · Easy", "2 h · Medium", "1 h 30 min · Hard"
export function recipeMeta({ minutes, difficulty }: Pick<SavedRecipe, 'minutes' | 'difficulty'>): string {
  const h = Math.floor(minutes / 60)
  const m = minutes % 60
  const time = h === 0 ? `${m} min` : m === 0 ? `${h} h` : `${h} h ${m} min`
  return `${time} · ${difficulty.charAt(0).toUpperCase()}${difficulty.slice(1)}`
}
