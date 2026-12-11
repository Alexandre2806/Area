import { useTranslation } from 'react-i18next'
import { Link } from 'react-router'
import PublicLayout from '../components/PublicLayout'

export default function NotFoundPage() {
  const { t } = useTranslation()

  return (
    <PublicLayout>
      <div className="sys">
        <div className="sys-box">
          <span className="state-icon">
            <span className="i i-compass" aria-hidden="true" />
          </span>
          <h1 className="t-h1">{t('notFound.title')}</h1>
          <p className="t-2">{t('notFound.text')}</p>
          <Link className="btn btn-primary" to="/">
            {t('notFound.back')}
          </Link>
          <span className="mono t-2">{t('notFound.code')}</span>
        </div>
      </div>
    </PublicLayout>
  )
}
