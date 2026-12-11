import { useTranslation } from 'react-i18next'
import { Link, useLocation, useNavigate } from 'react-router'
import { login } from '../api/auth'
import AuthForm from '../components/AuthForm'

export default function LoginPage() {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const registered = useLocation().state?.registered

  return (
    <AuthForm
      title={t('auth.loginTitle')}
      submitLabel={t('auth.login')}
      passwordAutoComplete="current-password"
      onSubmit={login}
      onSuccess={() => navigate('/')}
    >
      {registered && <output>{t('auth.registered')}</output>}
      <p>
        {t('auth.noAccount')} <Link to="/register">{t('auth.register')}</Link>
      </p>
    </AuthForm>
  )
}
