// Appels au spike FastAPI de Thomas (spikes/backend/fastapi), avec un client typé
// généré depuis sa description OpenAPI : un chemin ou un corps faux ne compile pas.
import createClient from 'openapi-fetch'
import type { paths } from './api/schema'
import type { Errors, Step, Workflow } from './builder'

// "/api" est redirigé vers le serveur par Vite (voir vite.ts) : pas de souci de CORS.
const client = createClient<paths>({ baseUrl: '/api' })

// Format de l'erreur 400 du spike FastAPI. Il n'est pas dans son OpenAPI
// (qui décrit encore l'erreur 422 par défaut) : on le décrit donc ici, à la main.
type ValidationError = { error: string; details: { field: string; message: string }[] }

export async function ping(): Promise<string> {
  const { data } = await client.GET('/ping')
  return String(data?.status ?? 'error')
}

// "service/action" → { service, action } ; le serveur du spike ignore le champ text.
const toNode = (s: Step) => {
  const [service = '', action = ''] = s.ref.split('/')
  return { service, action, text: s.text }
}

// Envoie le workflow. Renvoie les erreurs par champ, ou {} s'il est accepté.
export async function saveWorkflow(w: Workflow): Promise<Errors> {
  const body = { name: w.name, trigger: toNode(w.trigger), reactions: w.reactions.map(toNode) }
  const { response, error } = await client.POST('/workflows', { body })
  if (response.ok) return {}
  const details = (error as unknown as ValidationError).details ?? []
  return Object.fromEntries(details.map((d) => [d.field, d.message]))
}
