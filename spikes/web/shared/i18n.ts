// Textes de l'interface, les mêmes pour les 3 spikes. Chaque framework les charge
// avec sa bibliothèque d'i18n habituelle (react-i18next, vue-i18n, svelte-i18n).
// Dans chaque fichier, "switch" est le nom de l'autre langue et "switchLang" son code.
import en from './i18n/en.json'
import fr from './i18n/fr.json'

export const messages = { fr, en }

// Déclare la nouvelle langue sur <html lang> pour que les lecteurs d'écran
// prononcent correctement (WCAG 3.1.1), puis la renvoie au framework.
export function applyLanguage(lang: string): string {
  document.documentElement.lang = lang
  return lang
}
