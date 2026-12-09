import { Link, Outlet } from 'react-router'

// Cadre commun à toutes les pages : l'en-tête, puis la page courante.
export default function Layout() {
  return (
    <>
      <header>
        <Link to="/">AREA</Link>
      </header>
      <main>
        <Outlet />
      </main>
    </>
  )
}
