import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { trailApi } from '../api/trailApi';
import { TrailGrid } from '../components/TrailCard';

/** Omiljene staze korisnika, odnosno staze koje je autor objavio. */
export default function TrailCollectionPage({ kind }) {
  const [trails, setTrails] = useState(null);
  const favorites = kind === 'favorites';

  useEffect(() => {
    setTrails(null);
    (favorites ? trailApi.favorites() : trailApi.mine()).then(setTrails).catch(() => setTrails([]));
  }, [favorites]);

  return (
    <div className="container container--wide">
      <div className="page-title">
        <h1>{favorites ? 'Omiljene staze' : 'Moje staze'}</h1>
        {!favorites && <Link to="/trails/new" className="btn">+ Objavi stazu</Link>}
      </div>
      {!trails ? <div className="page-loading">Učitavanje...</div> : (
        <TrailGrid trails={trails}
          emptyText={favorites ? 'Još nemate omiljenih staza. Dodajte ih sa stranice staze (♡).' : 'Još niste objavili nijednu stazu.'} />
      )}
    </div>
  );
}
