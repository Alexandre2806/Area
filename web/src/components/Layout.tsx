import { Link, Outlet } from 'react-router'
import LanguageSwitch from './LanguageSwitch'

// Cadre commun à toutes les pages : l'en-tête, puis la page courante.
export default function Layout() {
  return (
    <>
      <header>
        <Link to="/">AREA</Link>
        <LanguageSwitch />
      </header>
      <main>
        <Outlet />
      </main>
    </>
  )
}
