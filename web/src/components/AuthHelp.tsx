import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import type { AuthError } from '../api/auth'
import Help from './Help'

const ICONS = {
  invalid_credentials: 'alert-circle',
  email_not_confirmed: 'alert-triangle',
  email_already_registered: 'alert-circle',
  too_many_attempts: 'lock',
  invalid_input: 'alert-circle',
  unknown: 'alert-circle',
} as const

type Props = {
  error: AuthError
  email: string
  minutes: number
  children?: ReactNode
}

// Une erreur de connexion ou d'inscription : le titre dit ce qui se passe, le texte quoi faire.
export default function AuthHelp({ error, email, minutes, children }: Props) {
  const { t } = useTranslation()

  return (
    <Help
      icon={ICONS[error]}
      warn={error === 'email_not_confirmed'}
      title={t(`auth.errors.${error}`)}
      text={t(`auth.help.${error}`, { email, minutes })}
    >
      {children}
    </Help>
  )
}
