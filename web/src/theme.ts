// Thème clair, sombre, ou celui du système. Le choix est gardé dans le navigateur.
export type Theme = 'light' | 'dark' | 'system'

const KEY = 'area.theme'
const systemDark = matchMedia('(prefers-color-scheme: dark)')

export function getTheme(): Theme {
  return (localStorage.getItem(KEY) as Theme | null) ?? 'system'
}

// Les variables de couleur suivent l'attribut data-theme de <html> (styles/tokens.css).
function apply() {
  const theme = getTheme()
  document.documentElement.dataset.theme = theme === 'system' ? (systemDark.matches ? 'dark' : 'light') : theme
}

export function setTheme(theme: Theme) {
  localStorage.setItem(KEY, theme)
  apply()
}

systemDark.addEventListener('change', apply)
apply()
