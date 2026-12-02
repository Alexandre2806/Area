// Logique du builder, commune aux 3 spikes : elle ne dépend d'aucun framework.
// Les spikes React, Vue et Svelte ne font que l'afficher : seule la partie « vue » change.
// Chaque fonction renvoie un nouveau workflow au lieu de modifier l'ancien,
// ce qui marche de la même façon dans les 3 frameworks.
import about from './about.json'

// Un nœud du workflow : « ref » vaut "service/action" ("" tant que rien n'est choisi),
// « text » est le message de la réaction, où l'on insère des données {{ … }}.
export type Step = { id: number; ref: string; text: string }
export type Workflow = { name: string; trigger: Step; reactions: Step[] }

// Erreurs renvoyées par le serveur, rangées par champ : { "reactions.1.service": "…" }.
export type Errors = Record<string, string>

type Item = { name: string; keys: string[] }

// Toutes les actions (ou réactions) du catalogue, sous la forme "service/action".
const items = (kind: 'actions' | 'reactions') =>
  about.services.flatMap((s) => s[kind].map((item: Item) => ({ ref: `${s.name}/${item.name}`, keys: item.keys })))
const actionItems = items('actions')
const reactionItems = items('reactions')

export const triggerRefs = actionItems.map((i) => i.ref)
export const reactionRefs = reactionItems.map((i) => i.ref)

// Chaque nœud reçoit un identifiant qui ne change jamais, même quand on le déplace.
let nextId = 1
const step = (): Step => ({ id: nextId++, ref: '', text: '' })

export const newWorkflow = (): Workflow => ({ name: '', trigger: step(), reactions: [step()] })

export const setTrigger = (w: Workflow, ref: string): Workflow => ({ ...w, trigger: { ...w.trigger, ref } })

export const addReaction = (w: Workflow): Workflow => ({ ...w, reactions: [...w.reactions, step()] })

export const removeReaction = (w: Workflow, id: number): Workflow => ({
  ...w,
  reactions: w.reactions.filter((s) => s.id !== id),
})

export const updateReaction = (w: Workflow, id: number, change: Partial<Step>): Workflow => ({
  ...w,
  reactions: w.reactions.map((s) => (s.id === id ? { ...s, ...change } : s)),
})

// Échange la réaction avec sa voisine du dessus (-1) ou du dessous (+1) ; ne fait rien au bord.
export function moveReaction(w: Workflow, id: number, delta: -1 | 1): Workflow {
  const reactions = [...w.reactions]
  const from = reactions.findIndex((s) => s.id === id)
  const to = from + delta
  if (to < 0 || to >= reactions.length) return w
  ;[reactions[from], reactions[to]] = [reactions[to], reactions[from]]
  return { ...w, reactions }
}

// Les données qu'une réaction peut utiliser : celles publiées par le déclencheur
// et par les réactions placées AVANT elle, jamais par celles d'après.
// Un nœud est nommé par son identifiant (node_7), pas par sa place :
// déplacer une réaction ne fait pas pointer ses références vers un autre nœud.
export function keysBefore(w: Workflow, index: number): string[] {
  const keysOf = (ref: string, items: { ref: string; keys: string[] }[]) => items.find((i) => i.ref === ref)?.keys ?? []
  const fromTrigger = keysOf(w.trigger.ref, actionItems).map((k) => `trigger.${k}`)
  const fromReactions = w.reactions
    .slice(0, index)
    .flatMap((s) => keysOf(s.ref, reactionItems).map((k) => `node_${s.id}.${k}`))
  return [...fromTrigger, ...fromReactions]
}

// Ajoute une référence {{ … }} à la fin du message. Le client n'évalue rien :
// c'est du texte, que le serveur remplacera à l'exécution.
export const insertKey = (text: string, key: string) => `${text}{{ ${key} }}`

// Vrai si le serveur a refusé ce champ ou l'un de ses sous-champs ("reactions.1" couvre "reactions.1.service").
export const hasError = (errors: Errors, path: string) =>
  Object.keys(errors).some((field) => field === path || field.startsWith(`${path}.`))

// Lit la valeur choisie dans un menu puis le remet sur « — Choisir — » (menu « Insérer une donnée »).
export function pick(select: HTMLSelectElement): string {
  const value = select.value
  select.value = ''
  return value
}

// Donne le focus à un élément après le prochain affichage (bouton déplacé, nœud supprimé…),
// pour que la personne au clavier ne perde pas sa place.
export const focusLater = (id: string) => requestAnimationFrame(() => document.getElementById(id)?.focus())
