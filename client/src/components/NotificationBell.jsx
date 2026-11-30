import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { notificationApi } from '../api/trailApi';
import { useAuth } from '../context/AuthContext';
import { useRealtimeEvent } from '../context/RealtimeContext';
import { formatDateTime } from '../utils/format';

const ICONS = { NOVI_PRELAZAK: '🥾', NEVREME: '⛈️', ZAHTEV_ZA_ULOGU: '📝' };

/** Zvonce u meniju: lista obavestenja iz baze + nova obavestenja u realnom vremenu. */
export default function NotificationBell() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [items, setItems] = useState([]);
  const [unread, setUnread] = useState(0);
  const [open, setOpen] = useState(false);
  const boxRef = useRef(null);

  useEffect(() => {
    if (!user) return;
    notificationApi.list().then((d) => {
      setItems(d.items);
      setUnread(d.unread_count);
    }).catch(() => {});
  }, [user?.id]); // eslint-disable-line react-hooks/exhaustive-deps

  useRealtimeEvent('notification', (n) => {
    setItems((list) => [n, ...list.filter((x) => x.id !== n.id)].slice(0, 50));
    setUnread((c) => c + 1);
  });

  // zatvaranje klikom van liste
  useEffect(() => {
    if (!open) return undefined;
    const close = (e) => { if (!boxRef.current?.contains(e.target)) setOpen(false); };
    document.addEventListener('mousedown', close);
    return () => document.removeEventListener('mousedown', close);
  }, [open]);

  const handleClick = async (n) => {
    if (!n.is_read) {
      setItems((list) => list.map((x) => (x.id === n.id ? { ...x, is_read: true } : x)));
      setUnread((c) => Math.max(0, c - 1));
      notificationApi.read(n.id).then((d) => setUnread(d.unread_count)).catch(() => {});
    }
    setOpen(false);
    if (n.trail_id) navigate(`/trails/${n.trail_id}`);
    else if (n.notification_type === 'ZAHTEV_ZA_ULOGU') navigate('/profile');
  };

  const readAll = async () => {
    await notificationApi.readAll();
    setItems((list) => list.map((x) => ({ ...x, is_read: true })));
    setUnread(0);
  };

  return (
    <div className="bell" ref={boxRef}>
      <button type="button" className="bell__button" onClick={() => setOpen((o) => !o)} aria-label="Obaveštenja">
        🔔{unread > 0 && <span className="bell__count">{unread > 99 ? '99+' : unread}</span>}
      </button>
      {open && (
        <div className="bell__panel">
          <div className="bell__head">
            <strong>Obaveštenja</strong>
            {unread > 0 && <button type="button" className="link-button link-button--plain" onClick={readAll}>Označi sve kao pročitano</button>}
          </div>
          {!items.length ? <p className="muted small bell__empty">Nema obaveštenja.</p> : (
            <ul>
              {items.map((n) => (
                <li key={n.id}>
                  <button type="button" className={`bell__item ${n.is_read ? '' : 'bell__item--unread'}`} onClick={() => handleClick(n)}>
                    <span className="bell__icon">{ICONS[n.notification_type] || '🔔'}</span>
                    <span>
                      <strong>{n.title}</strong>
                      <span className="bell__msg">{n.message}</span>
                      <span className="muted small">{formatDateTime(n.created_at)}</span>
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}
