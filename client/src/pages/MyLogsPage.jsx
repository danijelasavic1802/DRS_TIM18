import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { parseApiError } from '../api/http';
import { logApi } from '../api/trailApi';
import HikeLogForm from '../components/HikeLogForm';
import { WeatherLabel } from '../components/HikeLogsSection';
import { useToast } from '../context/ToastContext';
import { formatDate, formatDuration, formatNumber, mediaUrl } from '../utils/format';

/** Moj dnevnik prelazaka: pregled, izmena i brisanje sopstvenih zapisa. */
export default function MyLogsPage() {
  const { showToast } = useToast();
  const [logs, setLogs] = useState(null);
  const [editingId, setEditingId] = useState(null);

  const load = useCallback(() => {
    logApi.mine().then(setLogs).catch(() => setLogs([]));
  }, []);
  useEffect(load, [load]);

  const handleDelete = async (log) => {
    if (!window.confirm(`Obrisati prelazak staze „${log.trail_name}“ od ${formatDate(log.hike_date)}?`)) return;
    try {
      const res = await logApi.remove(log.id);
      showToast({ title: res.message, kind: 'success', duration: 2500 });
      load();
    } catch (err) {
      showToast({ title: parseApiError(err).message, kind: 'error' });
    }
  };

  if (!logs) return <div className="page-loading">Učitavanje...</div>;

  const totalKm = logs.reduce((s, l) => s + l.distance_km, 0);
  const totalMin = logs.reduce((s, l) => s + l.duration_min, 0);

  return (
    <div className="container container--wide">
      <div className="page-title"><h1>Moj dnevnik prelazaka</h1></div>
      <div className="stats">
        <div className="stat"><span>{logs.length}</span>zabeleženih prelazaka</div>
        <div className="stat"><span>{formatNumber(totalKm)}</span>pređenih kilometara</div>
        <div className="stat"><span>{formatDuration(totalMin) || '0 min'}</span>ukupno na stazi</div>
      </div>

      <section className="card">
        {!logs.length ? (
          <p className="muted">Dnevnik je prazan. Otvorite neku stazu i kliknite <strong>+ Zabeleži prelazak</strong>.</p>
        ) : (
          <ul className="logs">
            {logs.map((log) => (
              <li key={log.id} className="log">
                {editingId === log.id ? (
                  <div className="log__edit">
                    <h3>Izmena: {log.trail_name}</h3>
                    <HikeLogForm log={log} onSaved={() => { setEditingId(null); load(); }} onCancel={() => setEditingId(null)} />
                  </div>
                ) : (
                  <>
                    <div className="log__date">{formatDate(log.hike_date)}</div>
                    <div className="log__body">
                      <Link to={`/trails/${log.trail_id}`}><strong>{log.trail_name}</strong></Link>
                      <span className="muted small"> · {log.trail_mountain}</span>
                      <div className="log__facts">
                        <span>⏱️ {formatDuration(log.duration_min)}</span>
                        <span>📏 {formatNumber(log.distance_km)} km</span>
                        <WeatherLabel value={log.weather} />
                      </div>
                      <div className="row-actions">
                        <button type="button" className="link-button link-button--plain" onClick={() => setEditingId(log.id)}>Izmeni</button>
                        <button type="button" className="link-button" onClick={() => handleDelete(log)}>Obriši</button>
                      </div>
                    </div>
                    {log.image && <img src={mediaUrl(log.image)} alt="Sa staze" className="log__image" />}
                  </>
                )}
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
