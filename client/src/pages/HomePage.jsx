import { useAuth } from '../context/AuthContext';
import { GENDER_LABELS, ROLE_LABELS } from '../utils/constants';

export default function HomePage() {
  const { user } = useAuth();

  return (
    <div className="container">
      <section className="hero">
        <h1>Zdravo, {user.first_name}! 👋</h1>
        <p>Uspešno ste prijavljeni na platformu za razmenu planinarskih staza i uspona.</p>
      </section>

      <section className="card">
        <h2>Vaš profil</h2>
        <dl className="details">
          <dt>Ime i prezime</dt><dd>{user.first_name} {user.last_name}</dd>
          <dt>Email</dt><dd>{user.email}</dd>
          <dt>Uloga</dt><dd><span className={`badge badge--${user.role.toLowerCase()}`}>{ROLE_LABELS[user.role]}</span></dd>
          <dt>Datum rođenja</dt><dd>{new Date(user.birth_date).toLocaleDateString('sr-RS')}</dd>
          <dt>Pol</dt><dd>{GENDER_LABELS[user.gender]}</dd>
          <dt>Adresa</dt><dd>{user.street} {user.street_number}, {user.country}</dd>
          <dt>Član od</dt><dd>{new Date(user.created_at).toLocaleDateString('sr-RS')}</dd>
        </dl>
      </section>

      <p className="muted center">Staze, profil, zahtevi za ulogu autora i ostalo dolaze u sledećim etapama.</p>
    </div>
  );
}
