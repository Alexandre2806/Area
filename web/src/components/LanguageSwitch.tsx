import { useTranslation } from 'react-i18next'

// Bascule entre le français et l'anglais, sans recharger la page.
export default function LanguageSwitch() {
  const { t, i18n } = useTranslation()
  const other = i18n.language === 'fr' ? 'en' : 'fr'

  return (
    <button type="button" lang={other} aria-label={t('switchLanguageLabel')} onClick={() => i18n.changeLanguage(other)}>
      {t('switchLanguage')}
    </button>
  )
}
