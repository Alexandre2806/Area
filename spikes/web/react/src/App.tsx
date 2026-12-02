import { useEffect, useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { ping, saveWorkflow } from '../../shared/api'
import * as b from '../../shared/builder'
import { applyLanguage } from '../../shared/i18n'

// Le builder en React : l'état vit dans useState, toute la logique vient de shared/builder.ts.
export default function App() {
  const { t, i18n } = useTranslation()
  const [workflow, setWorkflow] = useState(b.newWorkflow)
  const [errors, setErrors] = useState<b.Errors>({})
  const [saved, setSaved] = useState(false)
  const [server, setServer] = useState('…')

  // Au premier affichage : vérifie que le serveur répond.
  useEffect(() => {
    ping().then(setServer)
  }, [])

  // Envoie le workflow ; le serveur renvoie les champs refusés, affichés à côté du bon nœud.
  async function save(event: FormEvent) {
    event.preventDefault()
    const result = await saveWorkflow(workflow)
    setErrors(result)
    setSaved(Object.keys(result).length === 0)
  }

  // Déplace une réaction et remet le focus sur le bouton utilisé, pour enchaîner au clavier.
  function move(id: number, delta: -1 | 1, button: string) {
    setWorkflow(b.moveReaction(workflow, id, delta))
    b.focusLater(button)
  }

  // Supprime une réaction ; le focus va sur « Ajouter » au lieu de se perdre.
  function remove(id: number) {
    setWorkflow(b.removeReaction(workflow, id))
    b.focusLater('add')
  }

  return (
    <main>
      <h1>{t('title')}</h1>
      <p>
        {t('server')} : {server}
      </p>
      <button type="button" lang={t('switchLang')} onClick={() => i18n.changeLanguage(applyLanguage(t('switchLang')))}>
        {t('switch')}
      </button>

      <form onSubmit={save} noValidate>
        <label htmlFor="name">{t('name')}</label>
        <input
          id="name"
          value={workflow.name}
          aria-invalid={b.hasError(errors, 'name')}
          aria-describedby={b.hasError(errors, 'name') ? 'name-error' : undefined}
          onChange={(e) => setWorkflow({ ...workflow, name: e.target.value })}
        />
        {b.hasError(errors, 'name') && <p id="name-error">{t('nameRequired')}</p>}

        <fieldset>
          <legend>{t('trigger')}</legend>
          <ActionSelect
            id="trigger"
            options={b.triggerRefs}
            value={workflow.trigger.ref}
            error={b.hasError(errors, 'trigger')}
            onChange={(ref) => setWorkflow(b.setTrigger(workflow, ref))}
          />
        </fieldset>

        <ol>
          {workflow.reactions.map((s, i) => (
            <li key={s.id}>
              <fieldset>
                <legend>
                  {t('reaction')} {i + 1}
                </legend>
                <ActionSelect
                  id={`action-${s.id}`}
                  options={b.reactionRefs}
                  value={s.ref}
                  error={b.hasError(errors, `reactions.${i}`)}
                  onChange={(ref) => setWorkflow(b.updateReaction(workflow, s.id, { ref }))}
                />
                <label htmlFor={`text-${s.id}`}>{t('message')}</label>
                <input
                  id={`text-${s.id}`}
                  value={s.text}
                  onChange={(e) => setWorkflow(b.updateReaction(workflow, s.id, { text: e.target.value }))}
                />
                <label htmlFor={`insert-${s.id}`}>{t('insert')}</label>
                <select
                  id={`insert-${s.id}`}
                  value=""
                  onChange={(e) =>
                    setWorkflow(b.updateReaction(workflow, s.id, { text: b.insertKey(s.text, b.pick(e.target)) }))
                  }
                >
                  <option value="">{t('choose')}</option>
                  {b.keysBefore(workflow, i).map((key) => (
                    <option key={key}>{key}</option>
                  ))}
                </select>
                <button type="button" id={`up-${s.id}`} onClick={() => move(s.id, -1, `up-${s.id}`)}>
                  {t('up')}
                </button>
                <button type="button" id={`down-${s.id}`} onClick={() => move(s.id, 1, `down-${s.id}`)}>
                  {t('down')}
                </button>
                <button type="button" onClick={() => remove(s.id)}>
                  {t('remove')}
                </button>
              </fieldset>
            </li>
          ))}
        </ol>
        {errors.reactions && <p>{t('needReaction')}</p>}

        <button type="button" id="add" onClick={() => setWorkflow(b.addReaction(workflow))}>
          {t('add')}
        </button>
        <button type="submit">{t('save')}</button>
        <p role="status">{saved && t('saved')}</p>
      </form>
    </main>
  )
}

type ActionSelectProps = { id: string; options: string[]; value: string; error: boolean; onChange: (ref: string) => void }

// Menu « Action », réutilisé pour le déclencheur et pour chaque réaction.
// Son message d'erreur lui est relié (aria-describedby) pour être lu par les lecteurs d'écran.
function ActionSelect({ id, options, value, error, onChange }: ActionSelectProps) {
  const { t } = useTranslation()
  return (
    <>
      <label htmlFor={id}>{t('action')}</label>
      <select
        id={id}
        value={value}
        aria-invalid={error}
        aria-describedby={error ? `${id}-error` : undefined}
        onChange={(e) => onChange(e.target.value)}
      >
        <option value="">{t('choose')}</option>
        {options.map((ref) => (
          <option key={ref}>{ref}</option>
        ))}
      </select>
      {error && <p id={`${id}-error`}>{t('chooseAction')}</p>}
    </>
  )
}
