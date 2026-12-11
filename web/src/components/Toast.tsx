import { useEffect, useEffectEvent } from 'react'
import { useTranslation } from 'react-i18next'

type Props = { title: string; text?: string; onClose: () => void }

// Confirme qu'une action a réussi, puis disparaît seule au bout de 5 secondes.
// À placer dans une zone aria-live toujours présente, pour que les lecteurs d'écran l'annoncent.
export default function Toast({ title, text, onClose }: Props) {
  const { t } = useTranslation()
  const close = useEffectEvent(onClose)

  useEffect(() => {
    const timer = setTimeout(close, 5000)
    return () => clearTimeout(timer)
  }, [])

  return (
    <div className="toast">
      <span className="i i-check-circle" aria-hidden="true" />
      <div className="toast-body">
        <span className="toast-title">{title}</span>
        {text && <span className="toast-text">{text}</span>}
      </div>
      <button type="button" className="toast-x" aria-label={t('toast.close')} onClick={onClose}>
        <span className="i i-x" aria-hidden="true" />
      </button>
    </div>
  )
}
