import { useTranslation } from 'react-i18next'
import { Link, Outlet } from 'react-router'
import LanguageSwitch from './LanguageSwitch'

// Cadre commun à toutes les pages : l'en-tête, puis la page courante.
export default function Layout() {
  const { t } = useTranslation()

  return (
    <>
      <header>
        <Link to="/">AREA</Link>
        <Link to="/login">{t('auth.login')}</Link>
        <LanguageSwitch />
      </header>
      <main>
        <Outlet />
      </main>
    </>
  )
}
