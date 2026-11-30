import { useNavigate } from 'react-router-dom';
import { TOKEN_KEY } from '../api/http';
import { useAuth } from '../context/AuthContext';
import { useRealtimeEvent } from '../context/RealtimeContext';
import { useToast } from '../context/ToastContext';

/** Globalna obrada real-time dogadjaja koji vaze na svakoj stranici. */
export default function RealtimeListeners() {
  const { user, refreshUser, setUser } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();

  // Administrator je odlucio o mom zahtevu za ulogu autora
  useRealtimeEvent('role_changed', (data) => {
    refreshUser().catch(() => {});
    showToast({
      title: data.title,
      message: data.message,
      kind: data.status === 'ODOBREN' ? 'success' : 'error',
      duration: 10000,
    });
  });

  // Administrator je obrisao moj nalog
  useRealtimeEvent('account_deleted', (data) => {
    localStorage.removeItem(TOKEN_KEY);
    setUser(null);
    showToast({ title: 'Nalog je obrisan', message: data.message, kind: 'error', duration: 10000 });
    navigate('/login', { replace: true });
  });

  // Novo obavestenje (npr. novi prelazak pracene staze, upozorenje o nevremenu)
  useRealtimeEvent('notification', (n) => {
    if (n.notification_type === 'ZAHTEV_ZA_ULOGU') return; // za to vec postoji poruka iznad
    showToast({ title: n.title, message: n.message, kind: n.notification_type === 'NEVREME' ? 'error' : 'info', duration: 8000 });
  });

  // Administrator: stigao je novi zahtev (prikazuje se na svakoj stranici)
  useRealtimeEvent('role_request_created', (data) => {
    if (user?.role !== 'ADMIN') return;
    showToast({
      title: 'Novi zahtev za ulogu autora',
      message: `${data.user.first_name} ${data.user.last_name} (${data.user.email})`,
      kind: 'info',
    });
  });

  return null;
}
