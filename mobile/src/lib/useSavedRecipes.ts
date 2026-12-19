import { useFocusEffect } from 'expo-router'
import { useCallback, useRef, useState } from 'react'
import { apiFetch } from './api'
import type { NewRecipe, SavedRecipe } from './types'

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
      const response = await apiFetch('/api/me/recipes/')
      const body: unknown = await response.json().catch(() => null)
      if (__DEV__) console.log('[recipes]', response.status, body)
      next =
        response.ok && Array.isArray(body)
          ? { status: 'ready', recipes: body as SavedRecipe[] }
          : { status: 'error' }
    } catch (error) {
      if (__DEV__) console.log('[recipes] request failed', error)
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

// A recipe saved from a link has no name until its caption is read.
export function recipeName({ name }: Pick<SavedRecipe, 'name'>): string {
  return name || 'New recipe'
}

// "40 min · Easy", "2 h · Medium", "1 h 30 min · Hard". Leaves out what isn't
// known yet; with neither, says where the recipe came from ("From TikTok").
export function recipeMeta({ minutes, difficulty, url }: Pick<SavedRecipe, 'minutes' | 'difficulty' | 'url'>): string {
  const parts: string[] = []
  if (minutes) {
    const h = Math.floor(minutes / 60)
    const m = minutes % 60
    parts.push(h === 0 ? `${m} min` : m === 0 ? `${h} h` : `${h} h ${m} min`)
  }
  if (difficulty) parts.push(`${difficulty.charAt(0).toUpperCase()}${difficulty.slice(1)}`)
  if (parts.length > 0) return parts.join(' · ')
  return `From ${sourceName(url)}`
}

function sourceName(url: string): string {
  const host = url.match(/^[a-z]+:\/\/([^/?#:]+)/i)?.[1]?.toLowerCase().replace(/^www\./, '') ?? ''
  if (/(^|\.)tiktok\.com$/.test(host)) return 'TikTok'
  if (/(^|\.)instagram\.com$/.test(host)) return 'Instagram'
  return host || 'a link'
}

// Save the recipe at `url` for the cook. Its name and the rest are read from
// the post in the background. Throws if the save fails.
export async function saveRecipeFromLink(url: string): Promise<SavedRecipe> {
  const body: NewRecipe = { url }
  const response = await apiFetch('/api/me/recipes/', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  const data: unknown = await response.json().catch(() => null)
  if (__DEV__) console.log('[add recipe]', response.status, data)
  if (!response.ok) throw new Error(`Saving the recipe failed with ${response.status}`)
  return data as SavedRecipe
}
