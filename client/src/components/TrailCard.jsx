import { Link } from 'react-router-dom';
import { DIFFICULTIES, TRAIL_TAGS, TRAIL_TYPES, labelOf } from '../utils/constants';
import { formatDuration, formatNumber, mediaUrl } from '../utils/format';
import StarRating from './StarRating';

export default function TrailCard({ trail }) {
  return (
    <Link to={`/trails/${trail.id}`} className="trail-card">
      <div className="trail-card__image" style={{ backgroundImage: `url(${mediaUrl(trail.image)})` }}>
        <span className={`difficulty difficulty--${trail.difficulty.toLowerCase()}`}>
          {labelOf(DIFFICULTIES, trail.difficulty)}
        </span>
      </div>
      <div className="trail-card__body">
        <div className="trail-card__meta">{trail.mountain_range} · {labelOf(TRAIL_TYPES, trail.trail_type)}</div>
        <h3>{trail.name}</h3>
        <div className="trail-card__rating">
          <StarRating value={trail.avg_rating} size={16} />
          <span className="muted small">
            {trail.rating_count ? `${formatNumber(trail.avg_rating)} (${trail.rating_count})` : 'bez ocena'}
            {' · '}♥ {trail.favorite_count}
          </span>
        </div>
        <div className="trail-card__facts">
          <span>📏 {formatNumber(trail.length_km)} km</span>
          <span>⛰️ {trail.highest_point_m} m</span>
          <span>⏱️ {formatDuration(trail.estimated_duration_min)}</span>
        </div>
        <div className="trail-card__tags">
          {TRAIL_TAGS.filter((t) => trail[t.key]).map((t) => (
            <span key={t.key} title={t.label}>{t.icon}</span>
          ))}
        </div>
        <div className="trail-card__author muted small">Autor: {trail.author.first_name} {trail.author.last_name}</div>
      </div>
    </Link>
  );
}

export function TrailGrid({ trails, emptyText = 'Nema staza.' }) {
  if (!trails.length) return <p className="muted center empty">{emptyText}</p>;
  return (
    <div className="trail-grid">
      {trails.map((t) => <TrailCard key={t.id} trail={t} />)}
    </div>
  );
}
