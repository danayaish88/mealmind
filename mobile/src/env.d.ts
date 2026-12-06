// Public build-time settings from mobile/.env.local (see .env.example).
declare namespace NodeJS {
  interface ProcessEnv {
    readonly EXPO_PUBLIC_SUPABASE_URL?: string
    readonly EXPO_PUBLIC_SUPABASE_PUBLISHABLE_KEY?: string
    readonly EXPO_PUBLIC_API_URL?: string
  }
}
