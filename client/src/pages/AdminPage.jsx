import { useCallback, useEffect, useMemo, useState } from 'react';
import { parseApiError } from '../api/http';
import { adminApi } from '../api/userApi';
import Avatar from '../components/Avatar';
import ReportsAdminTab from '../components/ReportsAdminTab';
import WeatherAdminTab from '../components/WeatherAdminTab';
import { useAuth } from '../context/AuthContext';
import { useRealtime, useRealtimeEvent } from '../context/RealtimeContext';
import { useToast } from '../context/ToastContext';
import { ROLE_LABELS } from '../utils/constants';
import { formatDate, formatDateTime } from '../utils/format';
import { validateRejectReason } from '../utils/validation';

const STATUS_LABELS = { NA_CEKANJU: 'Na čekanju', ODOBREN: 'Odobren', ODBIJEN: 'Odbijen' };

function upsert(list, item) {
  const rest = list.filter((x) => x.id !== item.id);
  return [item, ...rest].sort((a, b) => b.id - a.id);
}

/* ---------------- jedan zahtev na cekanju ---------------- */
function PendingRequest({ request, isNew, onDecided }) {
  const { showToast } = useToast();
  const [rejecting, setRejecting] = useState(false);
  const [reason, setReason] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const decide = async (action) => {
    if (action === 'reject') {
      const msg = validateRejectReason(reason);
      setError(msg || '');
      if (msg) return;
    }
    setBusy(true);
    try {
      const data = action === 'approve'
        ? await adminApi.approve(request.id)
        : await adminApi.reject(request.id, reason.trim());
      onDecided(data.request);
      showToast({ title: data.message, kind: 'success', duration: 4000 });
    } catch (err) {
      const parsed = parseApiError(err);
      setError(parsed.errors.reason || parsed.message);
    } finally {
      setBusy(false);
    }
  };

  const { user } = request;
  return (
    <li className={`request ${isNew ? 'request--new' : ''}`}>
      <div className="request__user">
        <Avatar user={user} size={44} />
        <div>
          <strong>{user.first_name} {user.last_name}</strong>
          <div className="muted small">{user.email} · poslato {formatDateTime(request.created_at)}</div>
        </div>
      </div>
      {!rejecting ? (
        <div className="row-actions">
          <button type="button" className="btn btn--small" disabled={busy} onClick={() => decide('approve')}>Odobri</button>
          <button type="button" className="btn btn--small btn--danger" disabled={busy} onClick={() => setRejecting(true)}>Odbij</button>
        </div>
      ) : (
        <div className="request__reject">
          <textarea
            rows={2}
            placeholder="Razlog odbijanja (biće poslat korisniku mejlom)"
            value={reason}
            onChange={(e) => { setReason(e.target.value); setError(''); }}
          />
          <div className="row-actions">
            <button type="button" className="btn btn--small btn--danger" disabled={busy} onClick={() => decide('reject')}>Potvrdi odbijanje</button>
            <button type="button" className="btn btn--small btn--outline" disabled={busy} onClick={() => { setRejecting(false); setError(''); }}>Odustani</button>
          </div>
        </div>
      )}
      {error && <span className="field__error">{error}</span>}
    </li>
  );
}

/* ---------------- zahtevi za ulogu ---------------- */
function RoleRequestsTab({ onChange }) {
  const [requests, setRequests] = useState([]);
  const [newIds, setNewIds] = useState(new Set());
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    adminApi.roleRequests().then(setRequests).finally(() => setLoading(false));
  }, []);

  // Real-time: novi zahtev stize bez osvezavanja stranice
  useRealtimeEvent('role_request_created', (request) => {
    setRequests((list) => upsert(list, request));
    setNewIds((ids) => new Set(ids).add(request.id));
  });
  // Odluka (i od drugog administratora)
  useRealtimeEvent('role_request_decided', (request) => {
    setRequests((list) => upsert(list, request));
  });

  const pending = requests.filter((r) => r.status === 'NA_CEKANJU');
  const decided = requests.filter((r) => r.status !== 'NA_CEKANJU');

  const handleDecided = (request) => {
    setRequests((list) => upsert(list, request));
    onChange();
  };

  if (loading) return <p className="muted">Učitavanje...</p>;

  return (
    <>
      <h3>Na čekanju ({pending.length})</h3>
      {pending.length === 0 ? (
        <p className="muted">Nema zahteva koji čekaju odluku. Novi zahtevi se ovde pojavljuju automatski.</p>
      ) : (
        <ul className="request-list">
          {pending.map((r) => (
            <PendingRequest key={r.id} request={r} isNew={newIds.has(r.id)} onDecided={handleDecided} />
          ))}
        </ul>
      )}

      <h3>Istorija odluka</h3>
      {decided.length === 0 ? <p className="muted">Još nema odluka.</p> : (
        <div className="table-wrap">
          <table className="table">
            <thead>
              <tr><th>Korisnik</th><th>Poslato</th><th>Odluka</th><th>Status</th><th>Razlog odbijanja</th></tr>
            </thead>
            <tbody>
              {decided.map((r) => (
                <tr key={r.id}>
                  <td>{r.user.first_name} {r.user.last_name}<div className="muted small">{r.user.email}</div></td>
                  <td>{formatDateTime(r.created_at)}</td>
                  <td>{formatDateTime(r.decided_at)}</td>
                  <td><span className={`status status--${r.status.toLowerCase()}`}>{STATUS_LABELS[r.status]}</span></td>
                  <td>{r.rejection_reason || '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}

/* ---------------- korisnici ---------------- */
function UsersTab({ onChange }) {
  const { user: me } = useAuth();
  const { showToast } = useToast();
  const [users, setUsers] = useState([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    adminApi.users().then(setUsers).finally(() => setLoading(false));
  }, []);

  useRealtimeEvent('user_registered', (u) => setUsers((list) => upsert(list, u)));
  useRealtimeEvent('user_deleted', ({ id }) => setUsers((list) => list.filter((u) => u.id !== id)));
  useRealtimeEvent('role_request_decided', (request) => {
    if (request.status !== 'ODOBREN') return;
    setUsers((list) => list.map((u) => (u.id === request.user.id ? { ...u, role: 'AUTOR' } : u)));
  });

  const handleDelete = async (u) => {
    if (!window.confirm(`Da li ste sigurni da želite da obrišete nalog korisnika ${u.first_name} ${u.last_name}?\nBrišu se i svi njegovi podaci.`)) return;
    try {
      const data = await adminApi.deleteUser(u.id);
      setUsers((list) => list.filter((x) => x.id !== u.id));
      onChange();
      showToast({ title: data.message, kind: 'success', duration: 3000 });
    } catch (err) {
      showToast({ title: parseApiError(err).message, kind: 'error' });
    }
  };

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) return users;
    return users.filter((u) => `${u.first_name} ${u.last_name} ${u.email}`.toLowerCase().includes(q));
  }, [users, search]);

  if (loading) return <p className="muted">Učitavanje...</p>;

  return (
    <>
      <input className="search" placeholder="Pretraga po imenu ili emailu..." value={search} onChange={(e) => setSearch(e.target.value)} />
      <div className="table-wrap">
        <table className="table">
          <thead>
            <tr><th /><th>Ime i prezime</th><th>Email</th><th>Uloga</th><th>Član od</th><th /></tr>
          </thead>
          <tbody>
            {filtered.map((u) => (
              <tr key={u.id}>
                <td><Avatar user={u} size={34} /></td>
                <td>{u.first_name} {u.last_name}</td>
                <td>{u.email}</td>
                <td><span className={`badge badge--${u.role.toLowerCase()}`}>{ROLE_LABELS[u.role]}</span></td>
                <td>{formatDate(u.created_at)}</td>
                <td className="right">
                  {u.role !== 'ADMIN' && u.id !== me.id && (
                    <button type="button" className="btn btn--small btn--danger" onClick={() => handleDelete(u)}>Obriši</button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {filtered.length === 0 && <p className="muted center">Nema korisnika za zadatu pretragu.</p>}
      </div>
    </>
  );
}

export default function AdminPage() {
  const { connected } = useRealtime();
  const [tab, setTab] = useState('requests');
  const [stats, setStats] = useState(null);

  const loadStats = useCallback(() => {
    adminApi.stats().then(setStats).catch(() => {});
  }, []);
  useEffect(loadStats, [loadStats]);
  // Brojevi se osvezavaju na svaki real-time dogadjaj, bez obzira na otvoren tab
  useRealtimeEvent('role_request_created', loadStats);
  useRealtimeEvent('role_request_decided', loadStats);
  useRealtimeEvent('user_registered', loadStats);
  useRealtimeEvent('user_deleted', loadStats);

  return (
    <div className="container container--wide">
      <div className="page-title">
        <h1>Administratorski panel</h1>
        <span className={`live ${connected ? 'live--on' : ''}`}>{connected ? 'Uživo (WebSocket)' : 'Povezivanje...'}</span>
      </div>

      {stats && (
        <div className="stats stats--six">
          <div className="stat"><span>{stats.users_total}</span>ukupno korisnika</div>
          <div className="stat"><span>{stats.planinari}</span>planinara</div>
          <div className="stat"><span>{stats.autori}</span>autora</div>
          <div className="stat"><span>{stats.trails_total}</span>staza</div>
          <div className="stat"><span>{stats.hikes_total}</span>prelazaka</div>
          <div className="stat stat--accent"><span>{stats.pending_requests}</span>zahteva na čekanju</div>
        </div>
      )}

      <div className="tabs">
        <button type="button" className={tab === 'requests' ? 'active' : ''} onClick={() => setTab('requests')}>Zahtevi za ulogu autora</button>
        <button type="button" className={tab === 'users' ? 'active' : ''} onClick={() => setTab('users')}>Korisnici</button>
        <button type="button" className={tab === 'weather' ? 'active' : ''} onClick={() => setTab('weather')}>Vremenska prognoza</button>
        <button type="button" className={tab === 'reports' ? 'active' : ''} onClick={() => setTab('reports')}>Izveštaji (PDF)</button>
      </div>

      <section className="card">
        {tab === 'requests' && <RoleRequestsTab onChange={loadStats} />}
        {tab === 'users' && <UsersTab onChange={loadStats} />}
        {tab === 'weather' && <WeatherAdminTab />}
        {tab === 'reports' && <ReportsAdminTab />}
      </section>
    </div>
  );
}
