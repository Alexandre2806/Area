<script setup lang="ts">
// Menu « Action », réutilisé pour le déclencheur et pour chaque réaction.
// Son message d'erreur lui est relié (aria-describedby) pour être lu par les lecteurs d'écran.
// En Vue, un composant réutilisable demande son propre fichier .vue.
import { useI18n } from 'vue-i18n'

defineProps<{ id: string; options: string[]; value: string; error: boolean }>()
const emit = defineEmits<{ change: [ref: string] }>()
const { t } = useI18n()
</script>

<template>
  <label :for="id">{{ t('action') }}</label>
  <select
    :id="id"
    :value="value"
    :aria-invalid="error"
    :aria-describedby="error ? `${id}-error` : undefined"
    @change="emit('change', ($event.target as HTMLSelectElement).value)"
  >
    <option value="">{{ t('choose') }}</option>
    <option v-for="option in options" :key="option">{{ option }}</option>
  </select>
  <p v-if="error" :id="`${id}-error`">{{ t('chooseAction') }}</p>
</template>
