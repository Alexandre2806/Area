import createClient from 'openapi-fetch'
import type { paths } from './schema'
import { getTokens, setTokens } from './session'

// Client typé, généré depuis le contrat docs/api/openapi.json (npm run api pour le régénérer).
// Les appels passent par /api : Vite (en dev) les renvoie au serveur, sans souci de CORS.
export const api = createClient<paths>({ baseUrl: '/api' })

// Chaque appel porte le token de la session ; un 401 veut dire session finie : retour à la connexion.
api.use({
  onRequest({ request }) {
    const tokens = getTokens()
    if (tokens) request.headers.set('Authorization', `Bearer ${tokens.access_token}`)
  },
  onResponse({ response }) {
    if (response.status === 401) setTokens(null)
  },
})
