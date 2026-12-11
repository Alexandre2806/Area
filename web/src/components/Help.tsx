import type { ReactNode } from 'react'

type Props = {
  icon: 'alert-circle' | 'alert-triangle' | 'lock'
  warn?: boolean
  title: string
  text: string
  children?: ReactNode
}

// Une erreur expliquée : ce qui s'est passé, puis quoi faire (boutons en children).
export default function Help({ icon, warn, title, text, children }: Props) {
  return (
    <div className={warn ? 'help warn' : 'help'} role="alert">
      <span className={`i i-${icon}`} aria-hidden="true" />
      <div className="help-body">
        <strong>{title}</strong>
        <span className="t-2">{text}</span>
        {children && <div className="help-actions">{children}</div>}
      </div>
    </div>
  )
}
