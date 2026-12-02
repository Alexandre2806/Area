import i18n from 'i18next'
import { createRoot } from 'react-dom/client'
import { initReactI18next } from 'react-i18next'
import { messages } from '../../shared/i18n'
import App from './App'

// i18next : une « ressource » par langue, le français par défaut.
i18n.use(initReactI18next).init({
  lng: 'fr',
  resources: { fr: { translation: messages.fr }, en: { translation: messages.en } },
})

createRoot(document.getElementById('app')!).render(<App />)
