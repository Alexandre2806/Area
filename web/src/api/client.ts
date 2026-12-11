import createClient from 'openapi-fetch'
import type { paths } from './schema'

// Client typé, généré depuis le contrat docs/api/openapi.json (npm run api pour le régénérer).
// Les appels passent par /api : Vite (en dev) les renvoie au serveur, sans souci de CORS.
export const api = createClient<paths>({ baseUrl: '/api' })
