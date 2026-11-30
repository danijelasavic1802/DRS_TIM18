import { useState } from 'react';

/**
 * Prikaz ocene zvezdicama. Ako je zadat onRate, korisnik moze da klikne i oceni (1-5).
 */
export default function StarRating({ value = 0, onRate, size = 20, disabled = false }) {
  const [hover, setHover] = useState(0);
  const shown = hover || value;
  const interactive = Boolean(onRate) && !disabled;

  return (
    <span className={`stars ${interactive ? 'stars--interactive' : ''}`} style={{ fontSize: size }}
      onMouseLeave={() => setHover(0)}>
      {[1, 2, 3, 4, 5].map((n) => {
        const fill = Math.max(0, Math.min(1, shown - n + 1));
        return (
          <button
            key={n}
            type="button"
            className="star"
            disabled={!interactive}
            onMouseEnter={() => interactive && setHover(n)}
            onClick={() => interactive && onRate(n)}
            aria-label={`${n} od 5`}
          >
            <span className="star__empty">★</span>
            <span className="star__full" style={{ width: `${fill * 100}%` }}>★</span>
          </button>
        );
      })}
    </span>
  );
}
