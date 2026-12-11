import { useRef, useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Link, useLocation, useNavigate } from 'react-router'
import { register, type AuthResult } from '../api/auth'
import AuthHelp from '../components/AuthHelp'
import { EmailField, PasswordField } from '../components/Fields'
import PublicLayout from '../components/PublicLayout'
import Steps from '../components/Steps'

// Seule règle du serveur pour le mot de passe : 8 caractères au moins.
const MIN_LENGTH = 8

export default function RegisterPage() {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const [email, setEmail] = useState<string>(useLocation().state?.email ?? '')
  const [password, setPassword] = useState('')
  const [result, setResult] = useState<AuthResult>(null)
  const emailInput = useRef<HTMLInputElement>(null)
  const longEnough = password.length >= MIN_LENGTH

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const outcome = await register(email, password)
    setResult(outcome)
    if (!outcome) navigate('/verify', { state: { email } })
  }

  function chooseOtherEmail() {
    setEmail('')
    setResult(null)
    emailInput.current?.focus()
  }

  return (
    <PublicLayout
      aside={
        <>
          {t('auth.haveAccount')} <Link to="/login">{t('auth.login')}</Link>
        </>
      }
    >
      <Steps current={0} />
      <div className="public-card">
        <div className="stack g8">
          <h1 className="public-title">{t('auth.registerTitle')}</h1>
          <p className="public-sub">{t('auth.registerSub')}</p>
        </div>
        <ul className="perks" aria-label={t('auth.perks.title')}>
          <li className="perk">
            <span className="i i-14 i-zap" aria-hidden="true" />
            {t('auth.perks.noCode')}
          </li>
          <li className="perk">
            <span className="i i-14 i-server" aria-hidden="true" />
            {t('auth.perks.alwaysOn')}
          </li>
        </ul>
        <form className="stack g16" onSubmit={submit}>
          <EmailField
            id="register-email"
            label={t('auth.email')}
            hint={t('auth.emailHint')}
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            invalid={result?.error === 'email_already_registered'}
            ref={emailInput}
          />
          {result && (
            <AuthHelp error={result.error} email={email} minutes={Math.ceil(result.retryAfter / 60)}>
              {result.error === 'email_already_registered' && (
                <>
                  <Link className="btn btn-secondary btn-sm" to="/login" state={{ email }}>
                    {t('auth.loginWithEmail')}
                  </Link>
                  <button className="btn btn-ghost btn-sm" type="button" onClick={chooseOtherEmail}>
                    {t('auth.otherEmail')}
                  </button>
                </>
              )}
            </AuthHelp>
          )}
          <PasswordField
            id="register-password"
            label={t('auth.choosePassword')}
            autoComplete="new-password"
            minLength={MIN_LENGTH}
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            aria-describedby="register-rules"
          >
            <div className="rules" id="register-rules">
              <div className="rules-head">
                <span className="t-small t-2">{t('auth.length')}</span>
                <span className={longEnough ? 'meter-label ok' : 'meter-label'}>
                  {t(longEnough ? 'auth.longEnough' : 'auth.tooShort')}
                </span>
              </div>
              <div className={longEnough ? 'meter ok' : 'meter'} aria-hidden="true">
                <span style={{ width: `${Math.min(password.length / MIN_LENGTH, 1) * 100}%` }} />
              </div>
              <ul>
                <li className={longEnough ? 'ok' : undefined}>
                  <span className="tick">{longEnough && <span className="i i-12 i-check" aria-hidden="true" />}</span>
                  {longEnough ? t('auth.ruleLength') : t('auth.ruleLengthLeft', { count: MIN_LENGTH - password.length })}
                </li>
              </ul>
            </div>
          </PasswordField>
          <button className="cta" type="submit">
            {t('auth.registerCta')}
            <span className="i i-arrow-right" aria-hidden="true" />
          </button>
          <p className="note">
            <span className="i i-14 i-info" aria-hidden="true" />
            {t('auth.nextEmail')}
          </p>
        </form>
        <p className="safe">
          <span className="i i-14 i-lock" aria-hidden="true" />
          {t('auth.safe')}
        </p>
      </div>
    </PublicLayout>
  )
}
