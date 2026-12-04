import { useEffect, useState } from 'react'
import './App.css'

function App() {
  const [health, setHealth] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    fetch('/api/health/')
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`)
        return res.json()
      })
      .then(setHealth)
      .catch((err) => setError(err.message))
  }, [])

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
    </main>
  )
}

export default App
