import { Navigate, Outlet } from 'react-router'
import { useLoggedIn } from '../api/session'

// Les pages placées sous cette route demandent d'être connecté.
export default function PrivateRoute() {
  return useLoggedIn() ? <Outlet /> : <Navigate to="/login" replace />
}
