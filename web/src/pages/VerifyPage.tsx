import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link, Navigate, useLocation } from 'react-router'
import { resendConfirmation } from '../api/auth'
import PublicLayout from '../components/PublicLayout'
import Steps from '../components/Steps'
import { useCountdown } from '../useCountdown'

// Le serveur limite les renvois : on attend une minute entre deux e-mails.
const RESEND_DELAY = 60

// Après l'inscription : le compte doit être confirmé avec le lien reçu par e-mail.
export default function VerifyPage() {
  const { t } = useTranslation()
  const email: string | undefined = useLocation().state?.email
  const [wait, setWait] = useCountdown(RESEND_DELAY)
  const [resent, setResent] = useState(false)

  if (!email) return <Navigate to="/register" replace />

  async function resend() {
    const result = await resendConfirmation(email!)
    setResent(!result)
    setWait(result?.retryAfter || RESEND_DELAY)
  }

  return (
    <PublicLayout
      aside={
        <>
          {t('auth.haveAccount')} <Link to="/login">{t('auth.login')}</Link>
        </>
      }
    >
      <Steps current={1} />
      <div className="public-card">
        <span className="big-icon">
          <span className="i i-mail-check" aria-hidden="true" />
        </span>
        <div className="stack g8">
          <h1 className="public-title">{t('verify.title')}</h1>
          <p className="public-sub">{t('verify.sub')}</p>
        </div>
        <div className="mailbox">
          <span className="i i-mail" aria-hidden="true" />
          <span>{email}</span>
          <Link className="t-small" to="/register" state={{ email }}>
            {t('verify.fix')}
          </Link>
        </div>
        <ol className="todo" aria-label={t('verify.todoTitle')}>
          {[1, 2, 3].map((n) => (
            <li key={n}>
              <span className="todo-n">{n}</span>
              {t(`verify.todo${n}`)}
            </li>
          ))}
        </ol>
        <div className="two">
          <a className="btn btn-secondary" href="https://mail.google.com" target="_blank" rel="noreferrer">
            <span className="i i-external" aria-hidden="true" />
            {t('verify.gmail')}
          </a>
          <a className="btn btn-secondary" href="https://outlook.live.com" target="_blank" rel="noreferrer">
            <span className="i i-external" aria-hidden="true" />
            {t('verify.outlook')}
          </a>
        </div>
        <div className="stack g8">
          <output className="t-small t-2">{resent ? t('verify.resent') : t('verify.spam')}</output>
          <button className="btn btn-ghost" type="button" disabled={wait > 0} onClick={resend}>
            <span className="i i-refresh" aria-hidden="true" />
            {wait > 0 ? t('verify.resendIn', { seconds: wait }) : t('auth.resend')}
          </button>
        </div>
      </div>
    </PublicLayout>
  )
}
