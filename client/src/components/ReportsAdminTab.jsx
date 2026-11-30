import { useCallback, useEffect, useState } from 'react';
import { parseApiError } from '../api/http';
import { reportApi } from '../api/trailApi';
import { useRealtimeEvent } from '../context/RealtimeContext';
import { useToast } from '../context/ToastContext';
import { formatDateTime, plural } from '../utils/format';

const STATUS = {
  U_IZRADI: { label: 'U izradi...', cls: 'na_cekanju' },
  ZAVRSEN: { label: 'Spreman', cls: 'odobren' },
  GRESKA: { label: 'Greška', cls: 'odbijen' },
};

/** Administrator: pregled podataka za izvestaj i generisanje PDF-a (u zasebnom procesu). */
export default function ReportsAdminTab() {
  const { showToast } = useToast();
  const [overview, setOverview] = useState(null);
  const [reports, setReports] = useState([]);
  const [creating, setCreating] = useState(false);

  const load = useCallback(() => {
    reportApi.overview().then(setOverview).catch(() => {});
    reportApi.list().then(setReports).catch(() => {});
  }, []);
  useEffect(load, [load]);

  // Zaseban proces je zavrsio PDF -> stize obavestenje preko WebSocket-a
  useRealtimeEvent('report_ready', (report) => {
    setReports((list) => [report, ...list.filter((r) => r.id !== report.id)]);
    showToast({
      title: report.status === 'ZAVRSEN' ? 'PDF izveštaj je spreman' : 'Izveštaj nije uspeo',
      message: report.status === 'ZAVRSEN' ? `Izveštaj ${report.id} možete preuzeti.` : report.error,
      kind: report.status === 'ZAVRSEN' ? 'success' : 'error',
    });
  });

  const create = async () => {
    setCreating(true);
    try {
      const data = await reportApi.create();
      setReports((list) => [data.report, ...list]);
      showToast({ title: data.message, kind: 'info', duration: 4000 });
      reportApi.overview().then(setOverview).catch(() => {});
    } catch (err) {
      showToast({ title: parseApiError(err).message, kind: 'error' });
    } finally {
      setCreating(false);
    }
  };

  const download = async (id) => {
    try {
      await reportApi.download(id);
    } catch {
      showToast({ title: 'Preuzimanje nije uspelo.', kind: 'error' });
    }
  };

  if (!overview) return <p className="muted">Učitavanje...</p>;
  const c = overview.counts;

  return (
    <>
      <div className="page-title">
        <h3>Sadržaj izveštaja</h3>
        <button type="button" className="btn" disabled={creating} onClick={create}>
          {creating ? 'Pokretanje...' : '📄 Generiši PDF izveštaj'}
        </button>
      </div>

      <div className="stats stats--compact stats--five">
        <div className="stat"><span>{c.users_total}</span>korisnika ukupno</div>
        <div className="stat"><span>{c.autori}</span>autora</div>
        <div className="stat"><span>{c.planinari}</span>planinara</div>
        <div className="stat"><span>{c.trails_total}</span>staza</div>
        <div className="stat stat--accent"><span>{c.hikes_total}</span>zabeleženih prelazaka</div>
      </div>

      <div className="report-grid">
        <div>
          <h4>Top 5 autora po prosečnoj oceni {overview.top_from_cache && <span className="cache-badge cache-badge--hit">⚡ iz Redis keša</span>}</h4>
          {!overview.top_authors.length ? <p className="muted">Još nema ocenjenih staza.</p> : (
            <table className="table">
              <thead><tr><th>#</th><th>Autor</th><th>Prosek</th><th>Ocena</th><th>Staza</th></tr></thead>
              <tbody>
                {overview.top_authors.map((a, i) => (
                  <tr key={a.id}>
                    <td>{i + 1}</td>
                    <td>{a.first_name} {a.last_name}</td>
                    <td><strong>{a.avg_rating.toFixed(2).replace('.', ',')}</strong></td>
                    <td>{a.rating_count}</td>
                    <td>{a.trail_count}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
        <div>
          <h4>Najposećeniji planinski masiv</h4>
          {!overview.most_visited ? <p className="muted">Još nema zabeleženih prelazaka.</p> : (
            <>
              <p className="most-visited">⛰️ <strong>{overview.most_visited.mountain_range}</strong> – {overview.most_visited.hikes} {plural(overview.most_visited.hikes, 'prelazak', 'prelaska', 'prelazaka')}</p>
              <table className="table">
                <thead><tr><th>Masiv</th><th>Prelazaka</th></tr></thead>
                <tbody>
                  {overview.by_mountain.map((m) => <tr key={m.mountain_range}><td>{m.mountain_range}</td><td>{m.hikes}</td></tr>)}
                </tbody>
              </table>
            </>
          )}
        </div>
      </div>

      <h3>Generisani izveštaji</h3>
      <p className="muted small">PDF pravi zaseban proces, pa se stranica ne blokira. Kada je izveštaj spreman, stiže obaveštenje.</p>
      {!reports.length ? <p className="muted">Još nema generisanih izveštaja.</p> : (
        <table className="table">
          <thead><tr><th>Oznaka</th><th>Zatražio</th><th>Vreme</th><th>Status</th><th /></tr></thead>
          <tbody>
            {reports.map((r) => (
              <tr key={r.id}>
                <td><code>{r.id}</code></td>
                <td>{r.requested_by}</td>
                <td>{formatDateTime(r.created_at)}</td>
                <td>
                  <span className={`status status--${STATUS[r.status]?.cls}`}>{STATUS[r.status]?.label || r.status}</span>
                  {r.pid && <span className="muted small"> proces {r.pid}</span>}
                </td>
                <td className="right">
                  {r.status === 'ZAVRSEN' && (
                    <button type="button" className="btn btn--small" onClick={() => download(r.id)}>⬇ Preuzmi PDF ({r.size_kb} KB)</button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </>
  );
}
