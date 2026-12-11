import { useState, type InputHTMLAttributes, type ReactNode, type Ref } from 'react'
import { useTranslation } from 'react-i18next'

type FieldProps = InputHTMLAttributes<HTMLInputElement> & {
  id: string
  label: string
  invalid?: boolean
  ref?: Ref<HTMLInputElement>
}

// Adresse e-mail, avec son icône et une aide facultative sous le champ.
export function EmailField({ id, label, hint, invalid, ...input }: FieldProps & { hint?: string }) {
  return (
    <div className="field">
      <label className="label" htmlFor={id}>
        {label}
      </label>
      <div className="input-group">
        <span className="i i-mail" aria-hidden="true" />
        <input
          className="input"
          id={id}
          name="email"
          type="email"
          autoComplete="email"
          required
          aria-invalid={invalid}
          aria-describedby={hint ? `${id}-hint` : undefined}
          {...input}
        />
      </div>
      {hint && (
        <span className="hint" id={`${id}-hint`}>
          {hint}
        </span>
      )}
    </div>
  )
}

// Mot de passe, avec un bouton pour l'afficher ; children = ce qui s'affiche dessous (règles).
export function PasswordField({ id, label, invalid, children, ...input }: FieldProps & { children?: ReactNode }) {
  const { t } = useTranslation()
  const [visible, setVisible] = useState(false)

  return (
    <div className="field">
      <label className="label" htmlFor={id}>
        {label}
      </label>
      <div className="input-group">
        <span className="i i-lock" aria-hidden="true" />
        <input className="input" id={id} name="password" type={visible ? 'text' : 'password'} required aria-invalid={invalid} {...input} />
        <button
          className="btn btn-ghost btn-icon btn-sm inline-btn"
          type="button"
          aria-label={t('auth.showPassword')}
          aria-pressed={visible}
          onClick={() => setVisible(!visible)}
        >
          <span className={visible ? 'i i-eye-off' : 'i i-eye'} aria-hidden="true" />
        </button>
      </div>
      {children}
    </div>
  )
}
