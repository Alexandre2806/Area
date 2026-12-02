import { mount } from 'svelte'
import { addMessages, init } from 'svelte-i18n'
import { messages } from '../../shared/i18n'
import App from './App.svelte'

// svelte-i18n : on déclare les deux langues, le français par défaut.
addMessages('fr', messages.fr)
addMessages('en', messages.en)
init({ fallbackLocale: 'fr', initialLocale: 'fr' })

mount(App, { target: document.getElementById('app')! })
