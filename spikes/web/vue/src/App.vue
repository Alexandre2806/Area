<script setup lang="ts">
// Le builder en Vue : l'état vit dans des ref(), toute la logique vient de shared/builder.ts.
import { onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { ping, saveWorkflow } from '../../shared/api'
import * as b from '../../shared/builder'
import { applyLanguage } from '../../shared/i18n'
import ActionSelect from './ActionSelect.vue'

const { t, locale } = useI18n()
const workflow = ref(b.newWorkflow())
const errors = ref<b.Errors>({})
const saved = ref(false)
const server = ref('…')

// Au premier affichage : vérifie que le serveur répond.
onMounted(async () => {
  server.value = await ping()
})

// Envoie le workflow ; le serveur renvoie les champs refusés, affichés à côté du bon nœud.
async function save() {
  errors.value = await saveWorkflow(workflow.value)
  saved.value = Object.keys(errors.value).length === 0
}

// Déplace une réaction et remet le focus sur le bouton utilisé, pour enchaîner au clavier.
function move(id: number, delta: -1 | 1, button: string) {
  workflow.value = b.moveReaction(workflow.value, id, delta)
  b.focusLater(button)
}

// Supprime une réaction ; le focus va sur « Ajouter » au lieu de se perdre.
function remove(id: number) {
  workflow.value = b.removeReaction(workflow.value, id)
  b.focusLater('add')
}
</script>

<template>
  <main>
    <h1>{{ t('title') }}</h1>
    <p>{{ t('server') }} : {{ server }}</p>
    <button type="button" :lang="t('switchLang')" @click="locale = applyLanguage(t('switchLang'))">
      {{ t('switch') }}
    </button>

    <form novalidate @submit.prevent="save">
      <label for="name">{{ t('name') }}</label>
      <input
        id="name"
        :value="workflow.name"
        :aria-invalid="b.hasError(errors, 'name')"
        :aria-describedby="b.hasError(errors, 'name') ? 'name-error' : undefined"
        @input="workflow = { ...workflow, name: ($event.target as HTMLInputElement).value }"
      />
      <p v-if="b.hasError(errors, 'name')" id="name-error">{{ t('nameRequired') }}</p>

      <fieldset>
        <legend>{{ t('trigger') }}</legend>
        <ActionSelect
          id="trigger"
          :options="b.triggerRefs"
          :value="workflow.trigger.ref"
          :error="b.hasError(errors, 'trigger')"
          @change="(ref: string) => (workflow = b.setTrigger(workflow, ref))"
        />
      </fieldset>

      <ol>
        <li v-for="(s, i) in workflow.reactions" :key="s.id">
          <fieldset>
            <legend>{{ t('reaction') }} {{ i + 1 }}</legend>
            <ActionSelect
              :id="`action-${s.id}`"
              :options="b.reactionRefs"
              :value="s.ref"
              :error="b.hasError(errors, `reactions.${i}`)"
              @change="(ref: string) => (workflow = b.updateReaction(workflow, s.id, { ref }))"
            />
            <label :for="`text-${s.id}`">{{ t('message') }}</label>
            <input
              :id="`text-${s.id}`"
              :value="s.text"
              @input="workflow = b.updateReaction(workflow, s.id, { text: ($event.target as HTMLInputElement).value })"
            />
            <label :for="`insert-${s.id}`">{{ t('insert') }}</label>
            <select
              :id="`insert-${s.id}`"
              value=""
              @change="
                workflow = b.updateReaction(workflow, s.id, {
                  text: b.insertKey(s.text, b.pick($event.target as HTMLSelectElement)),
                })
              "
            >
              <option value="">{{ t('choose') }}</option>
              <option v-for="key in b.keysBefore(workflow, i)" :key="key">{{ key }}</option>
            </select>
            <button :id="`up-${s.id}`" type="button" @click="move(s.id, -1, `up-${s.id}`)">{{ t('up') }}</button>
            <button :id="`down-${s.id}`" type="button" @click="move(s.id, 1, `down-${s.id}`)">{{ t('down') }}</button>
            <button type="button" @click="remove(s.id)">{{ t('remove') }}</button>
          </fieldset>
        </li>
      </ol>
      <p v-if="errors.reactions">{{ t('needReaction') }}</p>

      <button id="add" type="button" @click="workflow = b.addReaction(workflow)">{{ t('add') }}</button>
      <button type="submit">{{ t('save') }}</button>
      <p role="status">{{ saved ? t('saved') : '' }}</p>
    </form>
  </main>
</template>
