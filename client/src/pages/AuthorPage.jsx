import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { authorApi } from '../api/trailApi';
import Avatar from '../components/Avatar';
import StarRating from '../components/StarRating';
import { TrailGrid } from '../components/TrailCard';
import { ROLE_LABELS } from '../utils/constants';
import { formatDate, formatNumber } from '../utils/format';

/** Javni profil autora staze. */
export default function AuthorPage() {
  const { id } = useParams();
  const [author, setAuthor] = useState(null);
  const [notFound, setNotFound] = useState(false);

  useEffect(() => {
    setAuthor(null);
    authorApi.get(id).then(setAuthor).catch(() => setNotFound(true));
  }, [id]);

  if (notFound) {
    return (
      <div className="container center">
        <h1>Korisnik nije pronađen</h1>
        <Link to="/trails" className="btn">Nazad na staze</Link>
      </div>
    );
  }
  if (!author) return <div className="page-loading">Učitavanje...</div>;

  return (
    <div className="container container--wide">
      <section className="card profile-header">
        <Avatar user={author} size={96} />
        <div className="profile-header__info">
          <h1>{author.first_name} {author.last_name}</h1>
          <p className="muted">
            <span className={`badge badge--${author.role.toLowerCase()}`}>{ROLE_LABELS[author.role]}</span>
            {' '}· {author.country} · na platformi od {formatDate(author.joined_at)}
          </p>
        </div>
      </section>

      <div className="stats">
        <div className="stat"><span>{author.trail_count}</span>objavljenih staza</div>
        <div className="stat">
          <span>{author.avg_rating != null ? formatNumber(author.avg_rating, 2) : '—'}</span>
          {author.avg_rating != null
            ? <><StarRating value={author.avg_rating} size={14} /> prosečna ocena ({author.rating_count})</>
            : 'prosečna ocena (još nema ocena)'}
        </div>
        <div className="stat stat--accent">
          <span>{author.highest_peak ? `${author.highest_peak.height_m} m` : '—'}</span>
          {author.highest_peak ? (
            <>najviši osvojeni vrh: <Link to={`/trails/${author.highest_peak.trail_id}`}>{author.highest_peak.trail_name}</Link></>
          ) : 'najviši osvojeni vrh (nema prelazaka u dnevniku)'}
        </div>
        <div className="stat"><span>{author.hike_count}</span>zabeleženih prelazaka</div>
      </div>

      <h2>Staze koje je objavio/la</h2>
      <TrailGrid trails={author.trails} emptyText="Ovaj korisnik još nije objavio nijednu stazu." />
    </div>
  );
}
