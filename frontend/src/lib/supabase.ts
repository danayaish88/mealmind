import { createClient, type SupabaseClient } from '@supabase/supabase-js'

const url = import.meta.env.VITE_SUPABASE_URL
const publishableKey = import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY

// null until frontend/.env.local is filled in, so the app still runs without Supabase.
export const supabase: SupabaseClient | null =
  url && publishableKey ? createClient(url, publishableKey) : null

if (!supabase) {
  console.warn(
    'Supabase Auth is not configured: set VITE_SUPABASE_URL and VITE_SUPABASE_PUBLISHABLE_KEY in frontend/.env.local',
  )
}
