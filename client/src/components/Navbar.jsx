import { Link, NavLink, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useRealtime } from '../context/RealtimeContext';
import { ROLE_LABELS } from '../utils/constants';
import Avatar from './Avatar';
import NotificationBell from './NotificationBell';

export default function Navbar() {
  const { user, logout } = useAuth();
  const { connected } = useRealtime();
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
            <NavLink to="/trails">Staze</NavLink>
            <NavLink to="/favorites">Omiljene</NavLink>
            <NavLink to="/my-logs">Dnevnik</NavLink>
            {user.role === 'AUTOR' && <NavLink to="/my-trails">Moje staze</NavLink>}
            {user.role === 'ADMIN' && <NavLink to="/admin">Admin panel</NavLink>}
            <NotificationBell />
            <NavLink to="/profile" className="navbar__user" title="Moj profil">
              <span className="avatar-wrap">
                <Avatar user={user} size={30} />
                <span className={`dot ${connected ? 'dot--on' : ''}`}
                  title={connected ? 'Real-time veza je aktivna' : 'Nema real-time veze'} />
              </span>
              {user.first_name}
              <span className={`badge badge--${user.role.toLowerCase()}`}>{ROLE_LABELS[user.role]}</span>
            </NavLink>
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
