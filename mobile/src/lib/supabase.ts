import AsyncStorage from '@react-native-async-storage/async-storage'
import { createClient, type SupabaseClient } from '@supabase/supabase-js'
import { AppState } from 'react-native'

const url = process.env.EXPO_PUBLIC_SUPABASE_URL
const publishableKey = process.env.EXPO_PUBLIC_SUPABASE_PUBLISHABLE_KEY

// null until mobile/.env.local is filled in, so the app still runs without Supabase.
export const supabase: SupabaseClient | null =
  url && publishableKey
    ? createClient(url, publishableKey, {
        auth: {
          // Keep the session on the phone between launches.
          storage: AsyncStorage,
          persistSession: true,
          autoRefreshToken: true,
          // No browser URL to read a session from in a native app.
          detectSessionInUrl: false,
        },
      })
    : null

if (supabase) {
  // Refresh the token only while the app is in the foreground, as Supabase
  // recommends for React Native.
  AppState.addEventListener('change', (state) => {
    if (state === 'active') supabase.auth.startAutoRefresh()
    else supabase.auth.stopAutoRefresh()
  })
} else {
  console.warn(
    'Supabase Auth is not configured: set EXPO_PUBLIC_SUPABASE_URL and EXPO_PUBLIC_SUPABASE_PUBLISHABLE_KEY in mobile/.env.local',
  )
}
