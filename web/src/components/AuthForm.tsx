import { useState, type FormEvent, type ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import type { AuthError } from '../api/auth'

type Props = {
  title: string
  submitLabel: string
  passwordAutoComplete: 'current-password' | 'new-password'
  onSubmit: (email: string, password: string) => Promise<AuthError | null>
  onSuccess: () => void
  children: ReactNode
}

// Formulaire e-mail + mot de passe, commun à l'inscription et à la connexion.
// L'erreur renvoyée est un code, traduit ici dans la langue de l'utilisateur.
export default function AuthForm({ title, submitLabel, passwordAutoComplete, onSubmit, onSuccess, children }: Props) {
  const { t } = useTranslation()
  const [error, setError] = useState<AuthError | null>(null)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    const result = await onSubmit(String(form.get('email')), String(form.get('password')))
    setError(result)
    if (!result) onSuccess()
  }

  return (
    <form onSubmit={submit}>
      <h1>{title}</h1>
      <label htmlFor="email">{t('auth.email')}</label>
      <input id="email" name="email" type="email" autoComplete="email" required />
      <label htmlFor="password">{t('auth.password')}</label>
      <input id="password" name="password" type="password" autoComplete={passwordAutoComplete} minLength={8} required />
      {error && <p role="alert">{t(`auth.errors.${error}`)}</p>}
      <button type="submit">{submitLabel}</button>
      {children}
    </form>
  )
}
