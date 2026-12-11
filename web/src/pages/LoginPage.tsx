import { useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Link, useLocation, useNavigate } from 'react-router'
import { login, resendConfirmation, type AuthResult } from '../api/auth'
import AuthHelp from '../components/AuthHelp'
import { EmailField, PasswordField } from '../components/Fields'
import PublicLayout from '../components/PublicLayout'
import { useCountdown } from '../useCountdown'

export default function LoginPage() {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const [email, setEmail] = useState<string>(useLocation().state?.email ?? '')
  const [result, setResult] = useState<AuthResult>(null)
  const [locked, lock] = useCountdown()
  const minutes = Math.ceil(locked / 60)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const outcome = await login(email, String(new FormData(event.currentTarget).get('password')))
    setResult(outcome)
    if (!outcome) navigate('/')
    else if (outcome.error === 'too_many_attempts') lock(outcome.retryAfter)
  }

  async function resend() {
    await resendConfirmation(email)
    navigate('/verify', { state: { email } })
  }

  return (
    <PublicLayout
      aside={
        <>
          {t('auth.noAccount')} <Link to="/register">{t('auth.register')}</Link>
        </>
      }
    >
      <div className="public-card">
        <div className="stack g8">
          <h1 className="public-title">{t('auth.loginTitle')}</h1>
          <p className="public-sub">{t('auth.loginSub')}</p>
        </div>
        {result && (
          <AuthHelp error={result.error} email={email} minutes={minutes}>
            {result.error === 'email_not_confirmed' && (
              <button className="btn btn-secondary btn-sm" type="button" onClick={resend}>
                <span className="i i-refresh" aria-hidden="true" />
                {t('auth.resend')}
              </button>
            )}
          </AuthHelp>
        )}
        <form className="stack g16" onSubmit={submit}>
          <EmailField
            id="login-email"
            label={t('auth.email')}
            value={email}
            onChange={(event) => setEmail(event.target.value)}
          />
          <PasswordField
            id="login-password"
            label={t('auth.password')}
            autoComplete="current-password"
            invalid={result?.error === 'invalid_credentials'}
          />
          <button className="cta" type="submit" disabled={locked > 0}>
            {locked > 0 ? t('auth.retryIn', { minutes }) : t('auth.login')}
            {locked === 0 && <span className="i i-arrow-right" aria-hidden="true" />}
          </button>
        </form>
        <p className="public-foot">
          {t('auth.noAccount')} <Link to="/register">{t('auth.registerGuided')}</Link>
        </p>
      </div>
    </PublicLayout>
  )
}
