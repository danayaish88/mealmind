import { useEffect, useState } from 'react'
import './App.css'
import { apiFetch } from './lib/api.ts'
import type { HealthResponse, MeResponse } from './lib/types.ts'
import { useSession } from './lib/useSession.ts'

type MeResult = MeResponse | { error: string }

function App() {
  const [health, setHealth] = useState<HealthResponse | null>(null)
  const [error, setError] = useState<string | null>(null)
  const session = useSession()
  const [me, setMe] = useState<MeResult | null>(null)

  useEffect(() => {
    fetch('/api/health/')
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`)
        return res.json() as Promise<HealthResponse>
      })
      .then(setHealth)
      .catch((err: Error) => setError(err.message))
  }, [])

  // Confirm that Django accepts the Supabase token.
  useEffect(() => {
    if (!session) return
    apiFetch('/api/me/')
      .then(
        (res): Promise<MeResult> | MeResult =>
          res.ok ? (res.json() as Promise<MeResponse>) : { error: `HTTP ${res.status}` },
      )
      .then(setMe)
      .catch((err: Error) => setMe({ error: err.message }))
  }, [session])

  let account = 'checking…'
  if (session === null) account = 'not signed in'
  else if (me && 'error' in me) account = `signed in, but the API rejected the token (${me.error})`
  else if (me) account = `signed in as ${me.email}`

  return (
    <main>
      <h1>AI Meal Prep</h1>
      <p>
        Backend:{' '}
        {error
          ? `unreachable (${error})`
          : health
            ? `${health.status}, database ${health.database}`
            : 'checking…'}
      </p>
      <p>Account: {account}</p>
    </main>
  )
}

export default App
