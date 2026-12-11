import { useTranslation } from 'react-i18next'

// Choix de la langue, visible sur toutes les pages ; change le texte sans recharger.
// short : « FR » / « EN », pour la barre du haut sur téléphone.
export default function LanguageSwitch({ short }: { short?: boolean }) {
  const { t, i18n } = useTranslation()

  return (
    <label className="lang">
      <span className="i i-globe" aria-hidden="true" />
      <span className="sr-only">{t('language')}</span>
      <select value={i18n.language} onChange={(event) => i18n.changeLanguage(event.target.value)}>
        <option value="fr" lang="fr">
          {short ? 'FR' : 'Français'}
        </option>
        <option value="en" lang="en">
          {short ? 'EN' : 'English'}
        </option>
      </select>
      <span className="i i-14 i-chevron-down" aria-hidden="true" />
    </label>
  )
}
