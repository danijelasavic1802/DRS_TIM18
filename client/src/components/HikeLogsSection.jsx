import { useCallback, useEffect, useState } from 'react';
import { parseApiError } from '../api/http';
import { logApi } from '../api/trailApi';
import { useAuth } from '../context/AuthContext';
import { useRealtimeEvent } from '../context/RealtimeContext';
import { useToast } from '../context/ToastContext';
import { WEATHER } from '../utils/constants';
import { formatDate, formatDuration, formatNumber, mediaUrl } from '../utils/format';
import Avatar from './Avatar';
import HikeLogForm from './HikeLogForm';

export function WeatherLabel({ value }) {
  const w = WEATHER.find((x) => x.value === value);
  return <span>{w ? `${w.icon} ${w.label}` : value}</span>;
}

/** Lista prelazaka staze, rekord i forma za novi prelazak (na stranici staze). */
export default function HikeLogsSection({ trailId }) {
  const { user } = useAuth();
  const { showToast } = useToast();
  const [data, setData] = useState(null);
  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState(null);

  const load = useCallback(() => {
    logApi.forTrail(trailId).then(setData).catch(() => {});
  }, [trailId]);
  useEffect(load, [load]);

  // Neko drugi je zabelezio prelazak ove staze (stize pratiocima) - osvezi listu
  useRealtimeEvent('notification', (n) => {
    if (n.trail_id === trailId) load();
  });

  const handleDelete = async (log) => {
    if (!window.confirm('Obrisati ovaj zapis iz dnevnika?')) return;
    try {
      const res = await logApi.remove(log.id);
      showToast({ title: res.message, kind: 'success', duration: 2500 });
      load();
    } catch (err) {
      showToast({ title: parseApiError(err).message, kind: 'error' });
    }
  };

  if (!data) return <section className="card"><p className="muted">Učitavanje prelazaka...</p></section>;
  const { record, items } = data;

  return (
    <section className="card">
      <div className="page-title">
        <h2>Prelasci staze ({items.length})</h2>
        {!showForm && <button type="button" className="btn btn--small" onClick={() => setShowForm(true)}>+ Zabeleži prelazak</button>}
      </div>

      {record && (
        <div className="record">
          <span className="record__icon">🏆</span>
          <div>
            <div className="muted small">Rekordni (najbrži) prelazak</div>
            <strong>{formatDuration(record.duration_min)}</strong>
            {' – '}{record.user.first_name} {record.user.last_name}, {formatDate(record.hike_date)}
          </div>
        </div>
      )}

      {showForm && (
        <div className="log-form-wrap">
          <h3>Novi prelazak</h3>
          <HikeLogForm trailId={trailId} onSaved={() => { setShowForm(false); load(); }} onCancel={() => setShowForm(false)} />
        </div>
      )}

      {!items.length ? <p className="muted">Još niko nije zabeležio prelazak ove staze.</p> : (
        <ul className="logs">
          {items.map((log) => (
            <li key={log.id} className={`log ${record?.id === log.id ? 'log--record' : ''}`}>
              {editingId === log.id ? (
                <HikeLogForm log={log} onSaved={() => { setEditingId(null); load(); }} onCancel={() => setEditingId(null)} />
              ) : (
                <>
                  <Avatar user={log.user} size={38} />
                  <div className="log__body">
                    <div className="log__head">
                      <strong>{log.user.first_name} {log.user.last_name}</strong>
                      <span className="muted small">{formatDate(log.hike_date)}</span>
                      {record?.id === log.id && <span className="badge badge--record">🏆 rekord</span>}
                    </div>
                    <div className="log__facts">
                      <span>⏱️ {formatDuration(log.duration_min)}</span>
                      <span>📏 {formatNumber(log.distance_km)} km</span>
                      <WeatherLabel value={log.weather} />
                    </div>
                    {log.user.id === user.id && (
                      <div className="row-actions">
                        <button type="button" className="link-button link-button--plain" onClick={() => setEditingId(log.id)}>Izmeni</button>
                        <button type="button" className="link-button" onClick={() => handleDelete(log)}>Obriši</button>
                      </div>
                    )}
                  </div>
                  {log.image && (
                    <a href={mediaUrl(log.image)} target="_blank" rel="noreferrer">
                      <img src={mediaUrl(log.image)} alt="Sa staze" className="log__image" />
                    </a>
                  )}
                </>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
