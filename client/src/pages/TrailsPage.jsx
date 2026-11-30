import { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { trailApi } from '../api/trailApi';
import { TrailGrid } from '../components/TrailCard';
import { useAuth } from '../context/AuthContext';
import { DIFFICULTIES, SEASONS, TRAIL_TYPES } from '../utils/constants';

const SORTS = [
  { value: 'newest', label: 'Najnovije' },
  { value: 'rating', label: 'Najbolje ocenjene' },
  { value: 'favorites', label: 'Najviše u omiljenim' },
];

export default function TrailsPage() {
  const { user } = useAuth();
  const [params, setParams] = useSearchParams();
  const [data, setData] = useState(null);
  const [mountains, setMountains] = useState([]);
  const [search, setSearch] = useState(params.get('search') || '');

  const page = Number(params.get('page') || 1);

  useEffect(() => {
    trailApi.mountains().then(setMountains).catch(() => {});
  }, []);

  useEffect(() => {
    const query = Object.fromEntries(params.entries());
    trailApi.list({ ...query, per_page: 12 }).then(setData).catch(() => setData({ items: [], total: 0, pages: 1 }));
  }, [params]);

  const update = (key, value) => {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value); else next.delete(key);
    if (key !== 'page') next.delete('page');
    setParams(next);
  };

  // pretraga krece pola sekunde posle poslednjeg otkucaja
  useEffect(() => {
    const timer = setTimeout(() => {
      if ((params.get('search') || '') !== search.trim()) update('search', search.trim());
    }, 500);
    return () => clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [search]);

  const select = (key, label, options) => (
    <select value={params.get(key) || ''} onChange={(e) => update(key, e.target.value)} aria-label={label}>
      <option value="">{label}</option>
      {options.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
    </select>
  );

  return (
    <div className="container container--wide">
      <div className="page-title">
        <h1>Planinarske staze</h1>
        {user.role === 'AUTOR' && <Link to="/trails/new" className="btn">+ Objavi stazu</Link>}
      </div>

      <div className="filters card">
        <input className="search" placeholder="Pretraga po nazivu ili masivu..." value={search}
          onChange={(e) => setSearch(e.target.value)} />
        <div className="filters__row">
          {select('mountain', 'Svi masivi', mountains.map((m) => ({ value: m, label: m })))}
          {select('difficulty', 'Sve težine', DIFFICULTIES)}
          {select('type', 'Svi tipovi', TRAIL_TYPES)}
          {select('season', 'Sve sezone', SEASONS)}
          <select value={params.get('sort') || 'newest'} onChange={(e) => update('sort', e.target.value)} aria-label="Sortiranje">
            {SORTS.map((s) => <option key={s.value} value={s.value}>{s.label}</option>)}
          </select>
        </div>
      </div>

      {!data ? <div className="page-loading">Učitavanje...</div> : (
        <>
          <p className="muted small">Pronađeno staza: {data.total}</p>
          <TrailGrid trails={data.items} emptyText="Nema staza koje odgovaraju zadatim filterima." />
          {data.pages > 1 && (
            <div className="pagination">
              <button type="button" className="btn btn--small btn--outline" disabled={page <= 1} onClick={() => update('page', String(page - 1))}>← Prethodna</button>
              <span>Strana {page} od {data.pages}</span>
              <button type="button" className="btn btn--small btn--outline" disabled={page >= data.pages} onClick={() => update('page', String(page + 1))}>Sledeća →</button>
            </div>
          )}
        </>
      )}
    </div>
  );
}
