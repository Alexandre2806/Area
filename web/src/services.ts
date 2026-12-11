import type { components } from './api/schema'

export type Service = components['schemas']['ServiceInfo']

// Icône de chaque service connu ; un nouveau service du serveur prend la prise par défaut.
const ICONS: Record<string, string> = { timer: 'clock', gmail: 'mail', discord: 'message' }

export function serviceIcon(name: string) {
  return ICONS[name] ?? 'plug'
}
