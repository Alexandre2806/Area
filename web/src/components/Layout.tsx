import { useTranslation } from 'react-i18next'
import { Link, Outlet } from 'react-router'
import { logout } from '../api/auth'
import { useLoggedIn } from '../api/session'
import LanguageSwitch from './LanguageSwitch'

// Cadre commun à toutes les pages : l'en-tête, puis la page courante.
export default function Layout() {
  const { t } = useTranslation()
  const loggedIn = useLoggedIn()

  return (
    <>
      <header>
        <Link to="/">AREA</Link>
        {loggedIn ? (
          <button type="button" onClick={logout}>
            {t('auth.logout')}
          </button>
        ) : (
          <Link to="/login">{t('auth.login')}</Link>
        )}
        <LanguageSwitch />
      </header>
      <main>
        <Outlet />
      </main>
    </>
  )
}
