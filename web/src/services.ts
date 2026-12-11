import { useTranslation } from 'react-i18next'
import type { components } from './api/schema'

export type Service = components['schemas']['ServiceInfo']

// Icône de chaque service connu ; un nouveau service du serveur prend la prise par défaut.
const ICONS: Record<string, string> = { timer: 'clock', gmail: 'mail', discord: 'message' }

export function serviceIcon(name: string) {
  return ICONS[name] ?? 'plug'
}

// Compte à connecter (nom côté /oauth) pour chaque service ; les autres, comme le Timer, marchent sans connexion.
const ACCOUNTS: Record<string, string> = { gmail: 'google', discord: 'discord' }

export function serviceAccount(name: string): string | undefined {
  return ACCOUNTS[name]
}

// Textes d'un service (nom, actions, réglages) : la traduction si elle existe, sinon le texte du serveur.
export function useServiceText() {
  const { t } = useTranslation()
  return (service: string, key: string, fallback: string) =>
    t(`services.items.${service}.${key}`, { defaultValue: fallback })
}
