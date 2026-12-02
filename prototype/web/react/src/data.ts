// Données inventées, comme dans le prototype mobile : les 9 workflows de docs/planning/workflows.md.

// Les 8 services prévus : nom complet (lu par le lecteur d'écran) et abréviation (affichée).
export const services = {
  github: { name: 'GitHub', short: 'Gh' },
  gmail: { name: 'Gmail', short: 'Gm' },
  calendar: { name: 'Google Calendar', short: 'Ca' },
  discord: { name: 'Discord', short: 'Dc' },
  spotify: { name: 'Spotify', short: 'Sp' },
  timer: { name: 'Timer', short: 'Ti' },
  http: { name: 'HTTP', short: 'Ht' },
  ollama: { name: 'Ollama', short: 'IA' },
}

export type State = 'active' | 'error' | 'paused' | 'never'

export type Workflow = {
  title: string
  services: (keyof typeof services)[]
  lastRun: string
  result: string
  state: State
}

export const stateLabels: Record<State, string> = {
  active: 'Actif',
  error: 'En échec',
  paused: 'En pause',
  never: 'Nouveau',
}

export const workflows: Workflow[] = [
  { title: 'Nouvelle issue dans #dev', services: ['github', 'discord'], lastRun: 'Il y a 2 h', result: '1,2 s', state: 'active' },
  { title: 'Récap des nouvelles PR', services: ['github', 'gmail'], lastRun: 'Il y a 7 h', result: 'Échec', state: 'error' },
  { title: 'Push sur main dans #releases', services: ['github', 'discord'], lastRun: 'Hier', result: '800 ms', state: 'active' },
  { title: 'Email « bug » vers issue GitHub', services: ['gmail', 'github'], lastRun: 'Il y a 3 j', result: '1,5 s', state: 'active' },
  { title: "Rappel d'événement dans #event", services: ['calendar', 'discord'], lastRun: 'Il y a 5 h', result: '522 ms', state: 'active' },
  { title: 'Bienvenue aux nouveaux membres', services: ['discord', 'discord'], lastRun: 'Jamais exécuté', result: '', state: 'never' },
  { title: 'Playlist commune dans #music', services: ['spotify', 'discord'], lastRun: 'Il y a 9 j', result: 'En pause', state: 'paused' },
  { title: 'Résumé des emails du matin', services: ['timer', 'gmail', 'ollama'], lastRun: 'Il y a 2 h', result: '2,1 s', state: 'active' },
  { title: 'Health check dans #health', services: ['timer', 'http', 'discord'], lastRun: 'Il y a 12 min', result: '654 ms', state: 'active' },
]

export const isActive = (w: Workflow) => w.state === 'active'

export const filters = [
  { label: 'Tous', keep: () => true },
  { label: 'Actifs', keep: isActive },
  { label: 'En échec', keep: (w: Workflow) => w.state === 'error' },
]
