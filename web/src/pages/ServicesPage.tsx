import { useEffect, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { api } from '../api/client'
import Help from '../components/Help'
import { type Service, serviceIcon, useServiceText } from '../services'

type Capability = Service['actions'][number] | Service['reactions'][number]

function ServiceIcon({ name }: { name: string }) {
  return (
    <span className="svc">
      <span className={`i i-${serviceIcon(name)}`} aria-hidden="true" />
    </span>
  )
}

// Les actions (ou réactions) d'un service, avec leurs réglages et les données qu'elles fournissent.
function Capabilities({ service, kind }: { service: Service; kind: 'actions' | 'reactions' }) {
  const { t } = useTranslation()
  const text = useServiceText(service.name)
  const items: Capability[] = service[kind]
  if (items.length === 0) return null

  return (
    <section className="stack g12" aria-labelledby={`detail-${kind}`}>
      <h3 className="hstack g8 t-h3" id={`detail-${kind}`}>
        {t(`services.${kind}Title`)} <span className="count">{items.length}</span>
      </h3>
      <ul className="stack g12">
        {items.map((item) => (
          <li key={item.name} className="cap">
            <span className="cap-title hstack g8 t-label">
              <span className={`i ${kind === 'actions' ? 'i-zap' : 'i-play'}`} aria-hidden="true" />
              {text(item.name, item.description)}
            </span>
            {item.params.length > 0 && (
              <p className="provides">
                <span className="provides-label">{t('services.params')}</span>
                {item.params.map((param) => (
                  <span key={param.name} className="chip">
                    {text(param.name, param.description)}
                  </span>
                ))}
              </p>
            )}
            {'outputs' in item && item.outputs.length > 0 && (
              <p className="provides">
                <span className="provides-label">{t('services.outputs')}</span>
                {item.outputs.map((output) => (
                  <span key={output} className="chip">
                    {t(`services.output.${output}`, { defaultValue: output })}
                  </span>
                ))}
              </p>
            )}
          </li>
        ))}
      </ul>
    </section>
  )
}

// Tiroir de détail : une vraie boîte de dialogue (focus gardé dedans, Échap pour fermer).
function ServiceDetail({ service, onClose }: { service: Service; onClose: () => void }) {
  const { t } = useTranslation()
  const text = useServiceText(service.name)
  const ref = useRef<HTMLDialogElement>(null)

  useEffect(() => ref.current?.showModal(), [])

  return (
    <dialog ref={ref} className="drawer" aria-labelledby="detail-title" onClose={onClose}>
      <div className="drawer-head">
        <ServiceIcon name={service.name} />
        <h2 className="t-h2 grow" id="detail-title">
          {text('name', service.name)}
        </h2>
        <form method="dialog">
          <button className="btn btn-ghost btn-icon" aria-label={t('services.close')}>
            <span className="i i-x" aria-hidden="true" />
          </button>
        </form>
      </div>
      <div className="drawer-body">
        <p className="t-2">{text('desc', service.description)}</p>
        <Capabilities service={service} kind="actions" />
        <Capabilities service={service} kind="reactions" />
      </div>
    </dialog>
  )
}

function ServiceCard({ service, onDetail }: { service: Service; onDetail: () => void }) {
  const { t } = useTranslation()
  const text = useServiceText(service.name)
  const name = text('name', service.name)

  return (
    <li className="card svc-card">
      <ServiceIcon name={service.name} />
      <div className="stack g4 grow">
        <h2 className="t-h2">{name}</h2>
        <p className="t-2">{text('desc', service.description)}</p>
      </div>
      <span className="t-small t-2 tnum">
        {t('services.actions', { count: service.actions.length })} ·{' '}
        {t('services.reactions', { count: service.reactions.length })}
      </span>
      <div className="hstack g8">
        <button
          type="button"
          className="btn btn-secondary btn-sm"
          aria-label={`${t('services.detail')}, ${name}`}
          onClick={onDetail}
        >
          {t('services.detail')}
        </button>
      </div>
    </li>
  )
}

// Les services proposés par le serveur (/about.json).
export default function ServicesPage() {
  const { t } = useTranslation()
  const [services, setServices] = useState<Service[]>()
  const [failed, setFailed] = useState(false)
  const [attempt, setAttempt] = useState(0)
  const [detail, setDetail] = useState<Service>()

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
    <>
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
              <ServiceCard key={service.name} service={service} onDetail={() => setDetail(service)} />
            ))}
          </ul>
        )}
      </div>
      {detail && <ServiceDetail service={detail} onClose={() => setDetail(undefined)} />}
    </>
  )
}
