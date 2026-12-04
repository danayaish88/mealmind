import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    // Forward /api requests to the Django dev server
    proxy: {
      '/api': 'http://localhost:8000',
    },
  },
})
