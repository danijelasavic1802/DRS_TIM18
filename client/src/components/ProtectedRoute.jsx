import { Navigate, Outlet } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

/** Ruta dostupna samo prijavljenim korisnicima (opciono samo odredjenim ulogama). */
export function ProtectedRoute({ roles }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="page-loading">Učitavanje...</div>;
  if (!user) return <Navigate to="/login" replace />;
  if (roles && !roles.includes(user.role)) return <Navigate to="/" replace />;
  return <Outlet />;
}

/** Ruta dostupna samo neprijavljenim korisnicima (login, registracija). */
export function GuestRoute() {
  const { user, loading } = useAuth();
  if (loading) return <div className="page-loading">Učitavanje...</div>;
  if (user) return <Navigate to="/" replace />;
  return <Outlet />;
}
