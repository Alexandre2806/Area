import { useSyncExternalStore } from 'react'
import type { components } from './schema'

type Tokens = components['schemas']['TokensResponse']

// Tokens rendus par /auth/login, gardés dans le navigateur pour survivre au rechargement de la page.
const KEY = 'area.tokens'
const listeners = new Set<() => void>()
let tokens: Tokens | null = JSON.parse(localStorage.getItem(KEY) ?? 'null')

export function getTokens() {
  return tokens
}

// null = déconnexion. Les écrans abonnés (en-tête, routes privées) se mettent à jour tout seuls.
export function setTokens(next: Tokens | null) {
  tokens = next
  if (next) localStorage.setItem(KEY, JSON.stringify(next))
  else localStorage.removeItem(KEY)
  listeners.forEach((listener) => listener())
}

function subscribe(listener: () => void) {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

export function useLoggedIn() {
  return useSyncExternalStore(subscribe, () => tokens !== null)
}
