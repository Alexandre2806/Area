import { api } from './client'
import { setTokens } from './session'

// Codes d'erreur de l'auth renvoyés par le serveur (docs/api/README.md), traduits par les pages.
export type AuthError =
  | 'invalid_credentials'
  | 'email_not_confirmed'
  | 'email_already_registered'
  | 'too_many_attempts'
  | 'invalid_input'
  | 'unknown'

// null si tout va bien, sinon le code de l'erreur et, après trop d'essais, le nombre de secondes à attendre.
export type AuthResult = { error: AuthError; retryAfter: number } | null

// Le serveur répond {"detail": "<code>"}, ou {"detail": [...]} quand un champ est refusé (422, ex. e-mail invalide).
function failure(error: unknown, response: Response): AuthResult {
  const detail = (error as { detail?: unknown }).detail
  const code = typeof detail === 'string' ? (detail as AuthError) : Array.isArray(detail) ? 'invalid_input' : 'unknown'
  return { error: code, retryAfter: Number(response.headers.get('Retry-After') ?? 0) }
}

export async function register(email: string, password: string): Promise<AuthResult> {
  const { error, response } = await api.POST('/auth/register', { body: { email, password } })
  return error ? failure(error, response) : null
}

export async function login(email: string, password: string): Promise<AuthResult> {
  const { data, error, response } = await api.POST('/auth/login', { body: { email, password } })
  if (data) setTokens(data)
  return error ? failure(error, response) : null
}

// Renvoie le lien de confirmation (le serveur répond pareil que l'adresse existe ou non).
export async function resendConfirmation(email: string): Promise<AuthResult> {
  const { error, response } = await api.POST('/auth/resend-confirmation', { body: { email } })
  return error ? failure(error, response) : null
}

// Le serveur n'a pas de route de déconnexion : il suffit d'oublier les tokens.
export function logout() {
  setTokens(null)
}
