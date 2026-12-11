import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// En dev, /api/... est renvoyé au serveur : le mock (port 4010) par défaut, ou API_URL.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': {
        target: process.env.API_URL ?? 'http://localhost:4010',
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
    },
  },
})
