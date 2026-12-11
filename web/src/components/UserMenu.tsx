import { useEffect, useId, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { logout } from '../api/auth'
import { getTheme, setTheme, type Theme } from '../theme'

const THEMES = [
  { value: 'light', icon: 'sun' },
  { value: 'dark', icon: 'moon' },
  { value: 'system', icon: 'monitor' },
] as const

// « camille.martin@… » → « CM » ; sinon les deux premières lettres.
function initials(email: string) {
  const [first, second] = email.split('@')[0].split(/[._-]/)
  return second ? first[0] + second[0] : email.slice(0, 2)
}

type Props = {
  email: string
  compact?: boolean
}

// Bouton du compte (avatar + e-mail) qui ouvre : l'adresse connectée, le thème, la déconnexion.
// compact : l'avatar seul, pour la barre du haut sur téléphone.
export default function UserMenu({ email, compact }: Props) {
  const { t } = useTranslation()
  const [open, setOpen] = useState(false)
  const [theme, setThemeChoice] = useState(getTheme)
  const box = useRef<HTMLDivElement>(null)
  const menuId = useId()

  // Le menu se ferme avec Échap ou par un clic en dehors.
  useEffect(() => {
    if (!open) return
    const close = (event: KeyboardEvent | PointerEvent) => {
      const outside = event instanceof PointerEvent && !box.current?.contains(event.target as Node)
      if (outside || (event instanceof KeyboardEvent && event.key === 'Escape')) setOpen(false)
    }
    document.addEventListener('keydown', close)
    document.addEventListener('pointerdown', close)
    return () => {
      document.removeEventListener('keydown', close)
      document.removeEventListener('pointerdown', close)
    }
  }, [open])

  function chooseTheme(next: Theme) {
    setTheme(next)
    setThemeChoice(next)
  }

  return (
    <div ref={box}>
      <button
        className={compact ? 'btn btn-ghost btn-icon' : 'user-btn'}
        type="button"
        aria-expanded={open}
        aria-controls={menuId}
        onClick={() => setOpen(!open)}
      >
        <span className="avatar" aria-hidden="true">
          {initials(email)}
        </span>
        {compact ? (
          <span className="sr-only">{t('account.menu')}</span>
        ) : (
          <>
            <span className="user-mail">{email}</span>
            <span className="i i-chevron-up t-2" aria-hidden="true" />
          </>
        )}
      </button>
      {open && (
        <div className="menu user-menu" id={menuId}>
          <p className="menu-label">
            {t('account.signedInAs')}
            <strong>{email}</strong>
          </p>
          <div className="menu-sep" />
          <fieldset className="theme-pick">
            <legend className="menu-label">{t('theme.title')}</legend>
            <div className="seg">
              {THEMES.map(({ value, icon }) => (
                <button key={value} type="button" aria-pressed={theme === value} onClick={() => chooseTheme(value)}>
                  <span className={`i i-14 i-${icon}`} aria-hidden="true" />
                  {t(`theme.${value}`)}
                </button>
              ))}
            </div>
          </fieldset>
          <div className="menu-sep" />
          <button className="menu-item" type="button" onClick={logout}>
            <span className="i i-log-out" aria-hidden="true" />
            {t('auth.logout')}
          </button>
        </div>
      )}
    </div>
  )
}
