// Réglage Vite commun aux 3 spikes : les appels à /api partent vers le spike FastAPI
// (port 8080 par défaut, ou API_URL). Le navigateur ne parle qu'à Vite, donc pas de CORS.
export const proxy = {
  '/api': {
    target: process.env.API_URL ?? 'http://localhost:8080',
    rewrite: (path: string) => path.replace(/^\/api/, ''),
  },
}
