import { useTranslation } from 'react-i18next'

export default function HomePage() {
  const { t } = useTranslation()

  return (
    <div className="page">
      <div className="stack g4">
        <h1 className="t-h1">{t('home.title')}</h1>
        <p className="t-2">{t('home.text')}</p>
      </div>
    </div>
  )
}
