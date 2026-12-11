import { useTranslation } from 'react-i18next'
import { Link, useNavigate } from 'react-router'
import { register } from '../api/auth'
import AuthForm from '../components/AuthForm'

// Après l'inscription, on renvoie vers la connexion : le compte doit d'abord être confirmé par e-mail.
export default function RegisterPage() {
  const { t } = useTranslation()
  const navigate = useNavigate()

  return (
    <AuthForm
      title={t('auth.registerTitle')}
      submitLabel={t('auth.register')}
      passwordAutoComplete="new-password"
      onSubmit={register}
      onSuccess={() => navigate('/login', { state: { registered: true } })}
    >
      <p>
        {t('auth.haveAccount')} <Link to="/login">{t('auth.login')}</Link>
      </p>
    </AuthForm>
  )
}
