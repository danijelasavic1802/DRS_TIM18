import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { trailApi } from '../api/trailApi';
import { TrailGrid } from '../components/TrailCard';
import { useAuth } from '../context/AuthContext';
import { ROLE_LABELS } from '../utils/constants';

export default function HomePage() {
  const { user } = useAuth();
  const [popular, setPopular] = useState(null);

  useEffect(() => {
    trailApi.popular().then(setPopular).catch(() => setPopular({ items: [], from_cache: false }));
  }, []);

  return (
    <div className="container container--wide">
      <section className="hero">
        <h1>Zdravo, {user.first_name}! 👋</h1>
        <p>
          Prijavljeni ste kao <strong>{ROLE_LABELS[user.role]}</strong>. Pronađite novu stazu,
          ocenite pređene i podelite iskustva sa drugim planinarima.
        </p>
        <div className="row-actions">
          <Link to="/trails" className="btn btn--light">Sve staze</Link>
          {user.role === 'AUTOR' && <Link to="/trails/new" className="btn btn--light">+ Objavi stazu</Link>}
          {user.role === 'PLANINAR' && <Link to="/profile" className="btn btn--light">Postani autor</Link>}
          {user.role === 'ADMIN' && <Link to="/admin" className="btn btn--light">Administratorski panel</Link>}
        </div>
      </section>

      <div className="page-title">
        <h2>Najpopularnije staze</h2>
        {popular && (
          <span className={`cache-badge ${popular.from_cache ? 'cache-badge--hit' : ''}`}
            title="Lista najpopularnijih staza se čuva u Redis kešu i briše čim se promeni ocena, staza ili omiljene.">
            {popular.from_cache ? '⚡ iz Redis keša' : '🗄️ iz baze (sada upisano u keš)'}
          </span>
        )}
      </div>
      {!popular ? <div className="page-loading">Učitavanje...</div> : (
        <TrailGrid trails={popular.items} emptyText="Još nema objavljenih staza." />
      )}
    </div>
  );
}
