import type { ReactNode } from 'react'
import LanguageSwitch from './LanguageSwitch'
import Logo from './Logo'

type Props = {
  aside?: ReactNode
  children: ReactNode
}

// Cadre des pages hors connexion : logo, lien utile et langue en haut, contenu centré.
export default function PublicLayout({ aside, children }: Props) {
  return (
    <div className="public">
      <header className="public-top">
        <Logo />
        <div className="public-top-right">
          {aside && <span className="hide-mobile">{aside}</span>}
          <LanguageSwitch />
        </div>
      </header>
      <main className="public-main">{children}</main>
    </div>
  )
}
