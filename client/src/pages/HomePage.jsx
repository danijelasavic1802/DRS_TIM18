import { Link } from 'react-router-dom';
import Avatar from '../components/Avatar';
import { useAuth } from '../context/AuthContext';
import { GENDER_LABELS, ROLE_LABELS } from '../utils/constants';
import { formatDate } from '../utils/format';

export default function HomePage() {
  const { user } = useAuth();

  return (
    <div className="container">
      <section className="hero">
        <h1>Zdravo, {user.first_name}! 👋</h1>
        <p>Uspešno ste prijavljeni na platformu za razmenu planinarskih staza i uspona.</p>
        <div className="row-actions">
          <Link to="/profile" className="btn btn--light">Moj profil</Link>
          {user.role === 'ADMIN' && <Link to="/admin" className="btn btn--light">Administratorski panel</Link>}
        </div>
      </section>

      <section className="card">
        <div className="card__title-row">
          <Avatar user={user} size={56} />
          <h2>Vaš profil</h2>
        </div>
        <dl className="details">
          <dt>Ime i prezime</dt><dd>{user.first_name} {user.last_name}</dd>
          <dt>Email</dt><dd>{user.email}</dd>
          <dt>Uloga</dt><dd><span className={`badge badge--${user.role.toLowerCase()}`}>{ROLE_LABELS[user.role]}</span></dd>
          <dt>Datum rođenja</dt><dd>{formatDate(user.birth_date)}</dd>
          <dt>Pol</dt><dd>{GENDER_LABELS[user.gender]}</dd>
          <dt>Adresa</dt><dd>{user.street} {user.street_number}, {user.country}</dd>
          <dt>Član od</dt><dd>{formatDate(user.created_at)}</dd>
        </dl>
      </section>

      <p className="muted center">Planinarske staze, ocene, komentari i dnevnik prelazaka dolaze u sledećim etapama.</p>
    </div>
  );
}
