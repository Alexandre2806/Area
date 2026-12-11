import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { NavLink, Outlet } from 'react-router'
import { api } from '../api/client'
import LanguageSwitch from './LanguageSwitch'
import Logo from './Logo'
import UserMenu from './UserMenu'

// Les pages de l'application ; chaque nouvelle page s'ajoute ici et dans App.tsx.
const PAGES = [
  { to: '/', icon: 'workflow', label: 'nav.workflows' },
  { to: '/services', icon: 'plug', label: 'nav.services' },
] as const

function NavLinks({ className }: { className?: string }) {
  const { t } = useTranslation()
  return PAGES.map((page) => (
    <NavLink key={page.to} className={className} to={page.to} end>
      <span className={`i i-${page.icon}`} aria-hidden="true" />
      {t(page.label)}
    </NavLink>
  ))
}

// Cadre une fois connecté : menu à gauche sur ordinateur, barre du haut et onglets sur téléphone.
export default function AppLayout() {
  const { t } = useTranslation()
  const [email, setEmail] = useState('')

  useEffect(() => {
    api.GET('/auth/me').then(({ data }) => data && setEmail(data.email))
  }, [])

  return (
    <div className="app">
      <div className="shell">
        <nav className="sidenav" aria-label={t('nav.main')}>
          <div className="sidenav-top">
            <Logo />
          </div>
          <div className="nav-links">
            <NavLinks className="nav-link" />
          </div>
          <div className="sidenav-foot">
            <LanguageSwitch />
            <UserMenu email={email} />
          </div>
        </nav>
        <header className="mtop">
          <Logo />
          <div className="hstack g4">
            <LanguageSwitch short />
            <UserMenu email={email} compact />
          </div>
        </header>
        <main className="main">
          <Outlet />
        </main>
        <nav className="tabbar" aria-label={t('nav.main')}>
          <NavLinks />
        </nav>
      </div>
    </div>
  )
}
