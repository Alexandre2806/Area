import { createApp } from 'vue'
import { createI18n } from 'vue-i18n'
import { messages } from '../../shared/i18n'
import App from './App.vue'

// vue-i18n en mode Composition API (legacy: false), le français par défaut.
createApp(App).use(createI18n({ legacy: false, locale: 'fr', messages })).mount('#app')
