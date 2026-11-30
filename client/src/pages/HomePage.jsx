import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { authorApi, trailApi } from '../api/trailApi';
import Avatar from '../components/Avatar';
import StarRating from '../components/StarRating';
import { TrailGrid } from '../components/TrailCard';
import { useAuth } from '../context/AuthContext';
import { ROLE_LABELS } from '../utils/constants';
import { formatNumber, plural } from '../utils/format';

function CacheBadge({ fromCache }) {
  return (
    <span className={`cache-badge ${fromCache ? 'cache-badge--hit' : ''}`}
      title="Lista se čuva u Redis kešu i briše čim se promene ocene, staze ili omiljene.">
      {fromCache ? '⚡ iz Redis keša' : '🗄️ iz baze (sada upisano u keš)'}
    </span>
  );
}

export default function HomePage() {
  const { user } = useAuth();
  const [popular, setPopular] = useState(null);
  const [authors, setAuthors] = useState(null);

  useEffect(() => {
    trailApi.popular().then(setPopular).catch(() => setPopular({ items: [], from_cache: false }));
    authorApi.top().then(setAuthors).catch(() => setAuthors({ items: [], from_cache: false }));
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
        {popular && <CacheBadge fromCache={popular.from_cache} />}
      </div>
      {!popular ? <div className="page-loading">Učitavanje...</div> : (
        <TrailGrid trails={popular.items} emptyText="Još nema objavljenih staza." />
      )}

      <div className="page-title">
        <h2>Top autori</h2>
        {authors && <CacheBadge fromCache={authors.from_cache} />}
      </div>
      {authors && (
        <section className="card">
          {!authors.items.length ? <p className="muted">Još nema ocenjenih staza.</p> : (
            <ol className="top-authors">
              {authors.items.map((a, i) => (
                <li key={a.id}>
                  <span className="top-authors__place">{i + 1}.</span>
                  <Avatar user={a} size={40} />
                  <Link to={`/authors/${a.id}`} className="top-authors__name">{a.first_name} {a.last_name}</Link>
                  <StarRating value={a.avg_rating} size={16} />
                  <span className="muted small">
                    {formatNumber(a.avg_rating, 2)} ({a.rating_count} {plural(a.rating_count, 'ocena', 'ocene', 'ocena')})
                    {' · '}{a.trail_count} {plural(a.trail_count, 'staza', 'staze', 'staza')}
                  </span>
                </li>
              ))}
            </ol>
          )}
        </section>
      )}
    </div>
  );
}
