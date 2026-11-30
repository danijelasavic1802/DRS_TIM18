import { Link, NavLink, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { ROLE_LABELS } from '../utils/constants';

export default function Navbar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  return (
    <header className="navbar">
      <Link to="/" className="navbar__brand">⛰️ Planinarske staze</Link>
      <nav className="navbar__links">
        {user ? (
          <>
            <NavLink to="/" end>Početna</NavLink>
            <span className="navbar__user">
              {user.first_name} {user.last_name}
              <span className={`badge badge--${user.role.toLowerCase()}`}>{ROLE_LABELS[user.role]}</span>
            </span>
            <button type="button" className="btn btn--ghost" onClick={handleLogout}>Odjava</button>
          </>
        ) : (
          <>
            <NavLink to="/login">Prijava</NavLink>
            <NavLink to="/register" className="btn btn--small">Registracija</NavLink>
          </>
        )}
      </nav>
    </header>
  );
}
