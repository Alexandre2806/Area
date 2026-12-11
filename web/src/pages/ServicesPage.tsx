import { useEffect, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { api } from '../api/client'
import Help from '../components/Help'
import Toast from '../components/Toast'
import { type Service, serviceAccount, serviceIcon, useServiceText } from '../services'

type Capability = Service['actions'][number] | Service['reactions'][number]

// none : aucune connexion nécessaire ; on : compte connecté ; off : pas encore connecté ;
// pending : connexion en cours ; fail : la dernière connexion n'a pas abouti.
type Status = 'none' | 'on' | 'off' | 'pending' | 'fail'

const STATUS_ICONS: Record<Status, string> = {
  none: 'check',
  on: 'check-circle',
  off: 'circle-dashed',
  pending: 'loader spin',
  fail: 'x-circle',
}

// Ce que la carte et le tiroir affichent et proposent pour la connexion d'un service.
type Connection = { status: Status; connect: () => void; disconnect: () => void }

type Problem = { service: Service; kind: 'blocked' | 'unavailable' | 'expired' | 'failed'; retry: () => void }

// L'utilisateur a 5 minutes pour autoriser AREA dans la fenêtre du service.
const CONNECT_TIMEOUT = 5 * 60 * 1000

function ConnectionBadge({ status }: { status: Status }) {
  const { t } = useTranslation()
  return (
    <span className={`conn ${status}`}>
      <span className={`i i-${STATUS_ICONS[status]}`} aria-hidden="true" />
      {t(`services.status.${status}`)}
    </span>
  )
}

function ServiceIcon({ name }: { name: string }) {
  return (
    <span className="svc">
      <span className={`i i-${serviceIcon(name)}`} aria-hidden="true" />
    </span>
  )
}

// Bouton « Connecter » (ou « Réessayer », ou « Connexion… » pendant l'attente) ; rien si déjà connecté.
function ConnectButton({ name, connection }: { name: string; connection: Connection }) {
  const { t } = useTranslation()
  const { status } = connection

  if (status === 'pending') {
    return (
      <button type="button" className="btn btn-primary btn-sm" disabled aria-busy="true">
        <span className="i i-loader spin" aria-hidden="true" />
        {t('services.connecting')}
      </button>
    )
  }
  if (status !== 'off' && status !== 'fail') return null
  const label = t(status === 'fail' ? 'services.retry' : 'services.connect')
  return (
    <button type="button" className="btn btn-primary btn-sm" aria-label={`${label}, ${name}`} onClick={connection.connect}>
      {status === 'fail' && <span className="i i-refresh" aria-hidden="true" />}
      {label}
    </button>
  )
}

function DisconnectButton({ name, connection }: { name: string; connection: Connection }) {
  const { t } = useTranslation()
  if (connection.status !== 'on') return null
  const label = t('services.disconnect')
  return (
    <button type="button" className="btn btn-ghost btn-sm" aria-label={`${label}, ${name}`} onClick={connection.disconnect}>
      {label}
    </button>
  )
}

// Les actions (ou réactions) d'un service, avec leurs réglages et les données qu'elles fournissent.
function Capabilities({ service, kind }: { service: Service; kind: 'actions' | 'reactions' }) {
  const { t } = useTranslation()
  const text = useServiceText()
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
              {text(service.name, item.name, item.description)}
            </span>
            {item.params.length > 0 && (
              <p className="provides">
                <span className="provides-label">{t('services.params')}</span>
                {item.params.map((param) => (
                  <span key={param.name} className="chip">
                    {text(service.name, param.name, param.description)}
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

type DetailProps = { service: Service; connection: Connection; onClose: () => void }

// Tiroir de détail : une vraie boîte de dialogue (focus gardé dedans, Échap pour fermer).
function ServiceDetail({ service, connection, onClose }: DetailProps) {
  const { t } = useTranslation()
  const text = useServiceText()
  const ref = useRef<HTMLDialogElement>(null)
  const name = text(service.name, 'name', service.name)
  const { status } = connection

  useEffect(() => ref.current?.showModal(), [])

  return (
    <dialog ref={ref} className="drawer" aria-labelledby="detail-title" onClose={onClose}>
      <div className="drawer-head">
        <ServiceIcon name={service.name} />
        <div className="stack grow">
          <h2 className="t-h2" id="detail-title">
            {name}
          </h2>
          <ConnectionBadge status={status} />
        </div>
        <form method="dialog">
          <button className="btn btn-ghost btn-icon" aria-label={t('services.close')}>
            <span className="i i-x" aria-hidden="true" />
          </button>
        </form>
      </div>
      <div className="drawer-body">
        <p className="t-2">{text(service.name, 'desc', service.description)}</p>
        {status !== 'none' && (
          <div className="cap cap-row">
            <span className="t-label">{t(status === 'on' ? 'services.accountOn' : 'services.accountOff', { name })}</span>
            <ConnectButton name={name} connection={connection} />
            <DisconnectButton name={name} connection={connection} />
          </div>
        )}
        <Capabilities service={service} kind="actions" />
        <Capabilities service={service} kind="reactions" />
        {status === 'on' && (
          <p className="hstack g8 t-small t-2">
            <span className="i i-14 i-lock" aria-hidden="true" />
            {t('services.disconnectNote')}
          </p>
        )}
      </div>
    </dialog>
  )
}

type CardProps = { service: Service; connection: Connection; onDetail: () => void }

function ServiceCard({ service, connection, onDetail }: CardProps) {
  const { t } = useTranslation()
  const text = useServiceText()
  const name = text(service.name, 'name', service.name)
  const quiet = connection.status === 'off' || connection.status === 'fail'

  return (
    <li className="card svc-card">
      <div className="svc-card-top">
        <ServiceIcon name={service.name} />
        <ConnectionBadge status={connection.status} />
      </div>
      <div className="stack g4 grow">
        <h2 className="t-h2">{name}</h2>
        <p className="t-2">{text(service.name, 'desc', service.description)}</p>
      </div>
      <span className="t-small t-2 tnum">
        {t('services.actions', { count: service.actions.length })} ·{' '}
        {t('services.reactions', { count: service.reactions.length })}
      </span>
      <div className="hstack g8 wrap">
        <ConnectButton name={name} connection={connection} />
        <button
          type="button"
          className={`btn btn-sm ${quiet ? 'btn-ghost' : 'btn-secondary'}`}
          aria-label={`${t('services.detail')}, ${name}`}
          onClick={onDetail}
        >
          {t('services.detail')}
        </button>
        <DisconnectButton name={name} connection={connection} />
      </div>
    </li>
  )
}

// Les services proposés par le serveur (/about.json) et la connexion des comptes (/oauth).
export default function ServicesPage() {
  const { t } = useTranslation()
  const text = useServiceText()
  const [services, setServices] = useState<Service[]>()
  const [failed, setFailed] = useState(false)
  const [attempt, setAttempt] = useState(0)
  const [connected, setConnected] = useState<string[]>([])
  const [detail, setDetail] = useState<Service>()
  const [pending, setPending] = useState<Service>()
  const [problem, setProblem] = useState<Problem>()
  const [toast, setToast] = useState<{ title: string; text?: string }>()
  const poll = useRef<number>(undefined)
  const popup = useRef<Window>(null)

  useEffect(() => {
    Promise.all([api.GET('/about.json'), api.GET('/oauth/subscriptions')])
      .then(([about, subscriptions]) => {
        if (!about.data || !subscriptions.data) return setFailed(true)
        setServices(about.data.server.services)
        setConnected(subscriptions.data.map((subscription) => subscription.service))
      })
      .catch(() => setFailed(true))
  }, [attempt])

  // En quittant la page, on arrête d'attendre une connexion.
  useEffect(() => () => clearInterval(poll.current), [])

  const nameOf = (service: Service) => text(service.name, 'name', service.name)

  function statusOf(service: Service): Status {
    const account = serviceAccount(service.name)
    if (!account) return 'none'
    if (pending === service) return 'pending'
    if (connected.includes(account)) return 'on'
    return problem?.service === service ? 'fail' : 'off'
  }

  // Tant qu'aucun compte n'est connecté, on explique par où commencer.
  const fresh = services?.every((service) => statusOf(service) !== 'on')

  async function refreshConnected() {
    try {
      const { data } = await api.GET('/oauth/subscriptions')
      const accounts = data?.map((subscription) => subscription.service)
      if (accounts) setConnected(accounts)
      return accounts
    } catch {
      return undefined
    }
  }

  function stopWaiting() {
    clearInterval(poll.current)
    setPending(undefined)
  }

  function cancel() {
    stopWaiting()
    popup.current?.close()
  }

  function fail(service: Service, kind: Problem['kind']) {
    stopWaiting()
    setProblem({ service, kind, retry: () => connect(service) })
  }

  // Ouvre la page d'autorisation du service dans une petite fenêtre, puis vérifie toutes les
  // 1,5 s si le compte est connecté. Le serveur termine la connexion sur sa propre page :
  // on ne peut donc pas être prévenu directement, ni savoir si l'utilisateur a refusé.
  async function connect(service: Service) {
    const account = serviceAccount(service.name)
    if (!account) return
    clearInterval(poll.current)
    setProblem(undefined)
    // La fenêtre s'ouvre pendant le clic : ouverte plus tard, le navigateur la bloquerait.
    const opened = window.open('', 'area-oauth', 'popup,width=520,height=720')
    popup.current = opened
    if (!opened) return fail(service, 'blocked')
    setPending(service)
    try {
      const { data, response } = await api.GET('/oauth/{service}/authorize', {
        params: { path: { service: account } },
      })
      if (!data) {
        opened.close()
        return fail(service, response.status === 503 ? 'unavailable' : 'failed')
      }
      opened.location.href = data.url
    } catch {
      opened.close()
      return fail(service, 'failed')
    }
    const started = Date.now()
    poll.current = window.setInterval(async () => {
      const accounts = await refreshConnected()
      if (accounts?.includes(account)) {
        stopWaiting()
        opened.close()
        setToast({ title: t('services.connected', { name: nameOf(service) }), text: t('services.connectedText') })
      } else if (Date.now() - started > CONNECT_TIMEOUT) {
        fail(service, 'expired')
      }
    }, 1500)
  }

  async function disconnect(service: Service) {
    const account = serviceAccount(service.name)
    if (!account) return
    setProblem(undefined)
    try {
      const { response } = await api.DELETE('/oauth/{service}', { params: { path: { service: account } } })
      await refreshConnected()
      // 404 : le compte n'était déjà plus connecté, le résultat est le même.
      if (response.ok || response.status === 404) {
        return setToast({ title: t('services.disconnected', { name: nameOf(service) }) })
      }
    } catch {
      // Le serveur ne répond pas : le message d'erreur s'affiche juste en dessous.
    }
    setProblem({ service, kind: 'failed', retry: () => disconnect(service) })
  }

  const connectionOf = (service: Service): Connection => ({
    status: statusOf(service),
    connect: () => connect(service),
    disconnect: () => disconnect(service),
  })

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
        {pending && (
          <div className="help info">
            <span className="i i-loader spin" aria-hidden="true" />
            <div className="help-body">
              <strong>{t('services.pendingTitle', { name: nameOf(pending) })}</strong>
              <span className="t-2">{t('services.pendingText')}</span>
              <div className="help-actions">
                <button type="button" className="btn btn-secondary btn-sm" onClick={cancel}>
                  {t('services.cancel')}
                </button>
              </div>
            </div>
          </div>
        )}
        {problem && (
          <Help
            icon="alert-circle"
            title={t(`services.problem.${problem.kind}`, { name: nameOf(problem.service) })}
            text={t(`services.problemHelp.${problem.kind}`)}
          >
            <button type="button" className="btn btn-secondary btn-sm" onClick={problem.retry}>
              <span className="i i-refresh" aria-hidden="true" />
              {t('services.retry')}
            </button>
            <button type="button" className="btn btn-ghost btn-sm" onClick={() => setProblem(undefined)}>
              {t('services.dismiss')}
            </button>
          </Help>
        )}
        {fresh && !pending && (
          <p className="coach">
            <span className="i i-14 i-info" aria-hidden="true" />
            <span>
              <strong>{t('services.startTitle')}</strong> {t('services.startText')}
            </span>
          </p>
        )}
        {services && (
          <ul className="grid-auto" aria-label={t('services.list')}>
            {services.map((service) => (
              <ServiceCard
                key={service.name}
                service={service}
                connection={connectionOf(service)}
                onDetail={() => setDetail(service)}
              />
            ))}
          </ul>
        )}
      </div>
      {detail && (
        <ServiceDetail service={detail} connection={connectionOf(detail)} onClose={() => setDetail(undefined)} />
      )}
      <div className="toast-stack" aria-live="polite">
        {toast && <Toast key={toast.title} {...toast} onClose={() => setToast(undefined)} />}
      </div>
    </>
  )
}
