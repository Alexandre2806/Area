import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { api } from '../api/client'
import Help from '../components/Help'
import { type Service, serviceIcon } from '../services'

function ServiceCard({ service }: { service: Service }) {
  const { t } = useTranslation()
  // Textes traduits pour les services connus, sinon ceux envoyés par le serveur.
  const text = (key: string, fallback: string) => t(`services.items.${service.name}.${key}`, { defaultValue: fallback })

  return (
    <li className="card svc-card">
      <span className="svc">
        <span className={`i i-${serviceIcon(service.name)}`} aria-hidden="true" />
      </span>
      <div className="stack g4 grow">
        <h2 className="t-h2">{text('name', service.name)}</h2>
        <p className="t-2">{text('desc', service.description)}</p>
      </div>
      <span className="t-small t-2 tnum">
        {t('services.actions', { count: service.actions.length })} ·{' '}
        {t('services.reactions', { count: service.reactions.length })}
      </span>
    </li>
  )
}

// Les services proposés par le serveur (/about.json).
export default function ServicesPage() {
  const { t } = useTranslation()
  const [services, setServices] = useState<Service[]>()
  const [failed, setFailed] = useState(false)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    api
      .GET('/about.json')
      .then(({ data }) => (data ? setServices(data.server.services) : setFailed(true)))
      .catch(() => setFailed(true))
  }, [attempt])

  function retry() {
    setFailed(false)
    setAttempt(attempt + 1)
  }

  return (
    <div className="page">
      <div className="page-head">
        <div className="page-head-text">
          <h1 className="t-h1">{t('services.title')}</h1>
          <p className="t-2">{t('services.text')}</p>
        </div>
      </div>
      {failed && (
        <Help icon="alert-circle" title={t('services.error')} text={t('auth.help.unknown')}>
          <button type="button" className="btn btn-secondary btn-sm" onClick={retry}>
            <span className="i i-refresh" aria-hidden="true" />
            {t('services.retry')}
          </button>
        </Help>
      )}
      {services && (
        <ul className="grid-auto" aria-label={t('services.list')}>
          {services.map((service) => (
            <ServiceCard key={service.name} service={service} />
          ))}
        </ul>
      )}
    </div>
  )
}
