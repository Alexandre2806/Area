import { useTranslation } from 'react-i18next'

const STEPS = ['account', 'confirm', 'service', 'workflow'] as const

// Les 4 étapes pour démarrer, de la création du compte au premier workflow.
// Sur téléphone, une ligne de texte et une barre remplacent les pastilles.
export default function Steps({ current }: { current: number }) {
  const { t } = useTranslation()
  const label = t(`steps.${STEPS[current]}`)

  return (
    <>
      <ol className="steps" aria-label={t('steps.title')}>
        {STEPS.map((step, index) => (
          <li key={step} className={index < current ? 'step done' : 'step'} aria-current={index === current ? 'step' : undefined}>
            <span className="step-dot">{index < current ? <span className="i i-14 i-check" aria-hidden="true" /> : index + 1}</span>
            <span className="step-label">{t(`steps.${step}`)}</span>
          </li>
        ))}
      </ol>
      <div className="steps-mobile">
        <span className="label">{t('steps.mobile', { n: current + 1, total: STEPS.length, label })}</span>
        <div className="meter ok" aria-hidden="true">
          <span style={{ width: `${((current + 1) / STEPS.length) * 100}%` }} />
        </div>
      </div>
    </>
  )
}
