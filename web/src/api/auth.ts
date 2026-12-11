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

// Le serveur répond {"detail": "<code>"}, ou {"detail": [...]} quand un champ est refusé (422, ex. e-mail invalide).
function errorCode(error: unknown): AuthError {
  const detail = (error as { detail?: unknown }).detail
  if (typeof detail === 'string') return detail as AuthError
  return Array.isArray(detail) ? 'invalid_input' : 'unknown'
}

// Renvoie null si tout va bien, sinon le code de l'erreur.
export async function register(email: string, password: string): Promise<AuthError | null> {
  const { error } = await api.POST('/auth/register', { body: { email, password } })
  return error ? errorCode(error) : null
}

export async function login(email: string, password: string): Promise<AuthError | null> {
  const { data, error } = await api.POST('/auth/login', { body: { email, password } })
  if (data) setTokens(data)
  return error ? errorCode(error) : null
}

// Le serveur n'a pas de route de déconnexion : il suffit d'oublier les tokens.
export function logout() {
  setTokens(null)
}
