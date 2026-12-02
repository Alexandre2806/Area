<script lang="ts">
  // Le builder en Svelte : l'état vit dans des $state, toute la logique vient de shared/builder.ts.
  import { onMount } from 'svelte'
  import { _, locale } from 'svelte-i18n'
  import { ping, saveWorkflow } from '../../shared/api'
  import * as b from '../../shared/builder'
  import { applyLanguage } from '../../shared/i18n'

  let workflow = $state(b.newWorkflow())
  let errors = $state<b.Errors>({})
  let saved = $state(false)
  let server = $state('…')

  // Au premier affichage : vérifie que le serveur répond.
  onMount(async () => {
    server = await ping()
  })

  // Envoie le workflow ; le serveur renvoie les champs refusés, affichés à côté du bon nœud.
  async function save(event: SubmitEvent) {
    event.preventDefault()
    errors = await saveWorkflow(workflow)
    saved = Object.keys(errors).length === 0
  }

  // Déplace une réaction et remet le focus sur le bouton utilisé, pour enchaîner au clavier.
  function move(id: number, delta: -1 | 1, button: string) {
    workflow = b.moveReaction(workflow, id, delta)
    b.focusLater(button)
  }

  // Supprime une réaction ; le focus va sur « Ajouter » au lieu de se perdre.
  function remove(id: number) {
    workflow = b.removeReaction(workflow, id)
    b.focusLater('add')
  }
</script>

<!-- Menu « Action », réutilisé pour le déclencheur et pour chaque réaction. -->
<!-- Son message d'erreur lui est relié (aria-describedby) pour être lu par les lecteurs d'écran. -->
<!-- En Svelte, un « snippet » réutilisable peut rester dans le même fichier. -->
{#snippet actionSelect(id: string, options: string[], value: string, error: boolean, onchange: (ref: string) => void)}
  <label for={id}>{$_('action')}</label>
  <select
    {id}
    {value}
    aria-invalid={error}
    aria-describedby={error ? `${id}-error` : undefined}
    onchange={(e) => onchange(e.currentTarget.value)}
  >
    <option value="">{$_('choose')}</option>
    {#each options as option (option)}
      <option>{option}</option>
    {/each}
  </select>
  {#if error}<p id="{id}-error">{$_('chooseAction')}</p>{/if}
{/snippet}

<main>
  <h1>{$_('title')}</h1>
  <p>{$_('server')} : {server}</p>
  <button type="button" lang={$_('switchLang')} onclick={() => locale.set(applyLanguage($_('switchLang')))}>
    {$_('switch')}
  </button>

  <form novalidate onsubmit={save}>
    <label for="name">{$_('name')}</label>
    <input
      id="name"
      value={workflow.name}
      aria-invalid={b.hasError(errors, 'name')}
      aria-describedby={b.hasError(errors, 'name') ? 'name-error' : undefined}
      oninput={(e) => (workflow = { ...workflow, name: e.currentTarget.value })}
    />
    {#if b.hasError(errors, 'name')}<p id="name-error">{$_('nameRequired')}</p>{/if}

    <fieldset>
      <legend>{$_('trigger')}</legend>
      {@render actionSelect('trigger', b.triggerRefs, workflow.trigger.ref, b.hasError(errors, 'trigger'), (ref) =>
        (workflow = b.setTrigger(workflow, ref)),
      )}
    </fieldset>

    <ol>
      {#each workflow.reactions as s, i (s.id)}
        <li>
          <fieldset>
            <legend>{$_('reaction')} {i + 1}</legend>
            {@render actionSelect(`action-${s.id}`, b.reactionRefs, s.ref, b.hasError(errors, `reactions.${i}`), (ref) =>
              (workflow = b.updateReaction(workflow, s.id, { ref })),
            )}
            <label for="text-{s.id}">{$_('message')}</label>
            <input
              id="text-{s.id}"
              value={s.text}
              oninput={(e) => (workflow = b.updateReaction(workflow, s.id, { text: e.currentTarget.value }))}
            />
            <label for="insert-{s.id}">{$_('insert')}</label>
            <select
              id="insert-{s.id}"
              value=""
              onchange={(e) =>
                (workflow = b.updateReaction(workflow, s.id, { text: b.insertKey(s.text, b.pick(e.currentTarget)) }))}
            >
              <option value="">{$_('choose')}</option>
              {#each b.keysBefore(workflow, i) as key (key)}
                <option>{key}</option>
              {/each}
            </select>
            <button type="button" id="up-{s.id}" onclick={() => move(s.id, -1, `up-${s.id}`)}>{$_('up')}</button>
            <button type="button" id="down-{s.id}" onclick={() => move(s.id, 1, `down-${s.id}`)}>{$_('down')}</button>
            <button type="button" onclick={() => remove(s.id)}>{$_('remove')}</button>
          </fieldset>
        </li>
      {/each}
    </ol>
    {#if errors.reactions}<p>{$_('needReaction')}</p>{/if}

    <button type="button" id="add" onclick={() => (workflow = b.addReaction(workflow))}>{$_('add')}</button>
    <button type="submit">{$_('save')}</button>
    <p role="status">{saved ? $_('saved') : ''}</p>
  </form>
</main>
