import { defineConfig } from '@playwright/test'

// Un spike à la fois (SPIKE=react, vue ou svelte), à la même adresse : les mêmes tests valent pour les 3.
const spike = process.env.SPIKE ?? 'react'

// Le spike FastAPI tourne sur un port à part pendant les tests, pour ne jamais
// tomber sur un autre serveur déjà lancé sur 8080 sur la machine.
const api = 'http://localhost:18080'

export default defineConfig({
  reporter: 'list',
  use: { baseURL: 'http://localhost:4173', browserName: 'chromium' },
  webServer: [
    // Le spike FastAPI de Thomas, lancé tel quel (il lit son port dans PORT).
    {
      command: '.venv/bin/python main.py',
      cwd: '../backend/fastapi',
      env: { PORT: '18080' },
      url: `${api}/ping`,
    },
    // Le spike web déjà construit, servi par « vite preview », qui redirige /api vers FastAPI.
    {
      command: `npm run preview --workspace ${spike} -- --strictPort`,
      env: { API_URL: api },
      url: 'http://localhost:4173',
    },
  ],
})
