import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { parseApiError } from '../api/http';
import { followApi, trailApi } from '../api/trailApi';
import Avatar from '../components/Avatar';
import FormField from '../components/FormField';
import HikeLogsSection from '../components/HikeLogsSection';
import ImagePicker from '../components/ImagePicker';
import StarRating from '../components/StarRating';
import WeatherCard from '../components/WeatherCard';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import {
  DIFFICULTIES, SEASONS, TIMES_OF_DAY, TRAIL_TAGS, TRAIL_TYPES, labelOf,
} from '../utils/constants';
import { formatDateTime, formatDuration, formatNumber, mediaUrl, plural } from '../utils/format';
import { validateComment } from '../utils/validation';

/* ---------------- komentari ---------------- */
function Comments({ trailId, onCountChange }) {
  const { user } = useAuth();
  const { showToast } = useToast();
  const [comments, setComments] = useState([]);
  const [form, setForm] = useState({ title: '', text: '' });
  const [imageFile, setImageFile] = useState(null);
  const [errors, setErrors] = useState({});
  const [sending, setSending] = useState(false);

  useEffect(() => {
    trailApi.comments(trailId).then(setComments).catch(() => {});
  }, [trailId]);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setForm((f) => ({ ...f, [name]: value }));
    setErrors((er) => ({ ...er, [name]: undefined }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    const clientErrors = validateComment(form);
    setErrors(clientErrors);
    if (Object.keys(clientErrors).length) return;
    setSending(true);
    try {
      const data = await trailApi.addComment(trailId, { title: form.title.trim(), text: form.text.trim() }, imageFile);
      setComments((list) => [data.comment, ...list]);
      onCountChange(1);
      setForm({ title: '', text: '' });
      setImageFile(null);
      showToast({ title: data.message, kind: 'success', duration: 3000 });
    } catch (err) {
      const parsed = parseApiError(err);
      setErrors(parsed.errors);
      if (!Object.keys(parsed.errors).length) showToast({ title: parsed.message, kind: 'error' });
    } finally {
      setSending(false);
    }
  };

  const handleDelete = async (comment) => {
    if (!window.confirm('Obrisati komentar?')) return;
    try {
      await trailApi.deleteComment(trailId, comment.id);
      setComments((list) => list.filter((c) => c.id !== comment.id));
      onCountChange(-1);
    } catch (err) {
      showToast({ title: parseApiError(err).message, kind: 'error' });
    }
  };

  return (
    <section className="card">
      <h2>Komentari ({comments.length})</h2>
      <form className="comment-form" onSubmit={handleSubmit} noValidate>
        <FormField label="Naslov" name="title" value={form.title} onChange={handleChange} error={errors.title} />
        <FormField label="Tekst" name="text" error={errors.text}>
          <textarea id="text" name="text" rows={3} value={form.text} onChange={handleChange} />
        </FormField>
        <ImagePicker file={imageFile} onChange={setImageFile} label="Slika sa staze (opciono)" error={errors.image} buttonText="Dodaj sliku" />
        <button type="submit" className="btn" disabled={sending}>{sending ? 'Slanje...' : 'Objavi komentar'}</button>
      </form>

      <ul className="comments">
        {comments.map((c) => (
          <li key={c.id} className="comment">
            <Avatar user={c.user} size={40} />
            <div className="comment__body">
              <div className="comment__head">
                <strong>{c.user.first_name} {c.user.last_name}</strong>
                <span className="muted small">{formatDateTime(c.created_at)}</span>
                {(c.user.id === user.id || user.role === 'ADMIN') && (
                  <button type="button" className="link-button" onClick={() => handleDelete(c)}>Obriši</button>
                )}
              </div>
              <h4>{c.title}</h4>
              <p>{c.text}</p>
              {c.image && (
                <a href={mediaUrl(c.image)} target="_blank" rel="noreferrer">
                  <img src={mediaUrl(c.image)} alt={c.title} className="comment__image" />
                </a>
              )}
            </div>
          </li>
        ))}
        {!comments.length && <p className="muted">Još nema komentara. Budite prvi!</p>}
      </ul>
    </section>
  );
}

/* ---------------- stranica staze ---------------- */
export default function TrailDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { showToast } = useToast();
  const [trail, setTrail] = useState(null);
  const [notFound, setNotFound] = useState(false);
  const [busy, setBusy] = useState(false);

  const load = useCallback(() => {
    trailApi.get(id).then(setTrail).catch(() => setNotFound(true));
  }, [id]);
  useEffect(load, [load]);

  if (notFound) {
    return (
      <div className="container center">
        <h1>Staza nije pronađena</h1>
        <Link to="/trails" className="btn">Nazad na staze</Link>
      </div>
    );
  }
  if (!trail) return <div className="page-loading">Učitavanje...</div>;

  const run = async (action) => {
    setBusy(true);
    try {
      const data = await action();
      setTrail(data.trail);
      showToast({ title: data.message, kind: 'success', duration: 2500 });
    } catch (err) {
      showToast({ title: parseApiError(err).message, kind: 'error' });
    } finally {
      setBusy(false);
    }
  };

  const toggleFollow = async () => {
    setBusy(true);
    try {
      const data = trail.is_following ? await followApi.unfollow(trail.id) : await followApi.follow(trail.id);
      setTrail((t) => ({ ...t, is_following: data.is_following, follower_count: data.follower_count }));
      showToast({ title: data.message, kind: 'success', duration: 3000 });
    } catch (err) {
      showToast({ title: parseApiError(err).message, kind: 'error' });
    } finally {
      setBusy(false);
    }
  };

  const handleDelete = async () => {
    if (!window.confirm(`Da li sigurno želite da obrišete stazu „${trail.name}“?\nBrišu se i sve ocene, komentari i prelasci.`)) return;
    try {
      const data = await trailApi.remove(trail.id);
      showToast({ title: data.message, kind: 'success', duration: 3000 });
      navigate('/my-trails');
    } catch (err) {
      showToast({ title: parseApiError(err).message, kind: 'error' });
    }
  };

  const facts = [
    ['Dužina', `${formatNumber(trail.length_km)} km`],
    ['Ukupan uspon', `${trail.elevation_gain_m} m`],
    ['Najviša tačka', `${trail.highest_point_m} m n.v.`],
    ['Trajanje', formatDuration(trail.estimated_duration_min)],
    ['Težina', labelOf(DIFFICULTIES, trail.difficulty)],
    ['Tip staze', labelOf(TRAIL_TYPES, trail.trail_type)],
    ['Sezona', labelOf(SEASONS, trail.season)],
    ['Polazak', labelOf(TIMES_OF_DAY, trail.start_time_of_day)],
    ['Veličina grupe (broj osoba)', trail.recommended_group_size.replace('-', '–')],
    ['Koordinate vrha', `${trail.peak_latitude}, ${trail.peak_longitude}`],
  ];

  return (
    <div className="container container--wide">
      <section className="trail-hero" style={{ backgroundImage: `url(${mediaUrl(trail.image)})` }}>
        <div className="trail-hero__overlay">
          <div className="trail-hero__meta">{trail.mountain_range}</div>
          <h1>{trail.name}</h1>
          <div className="trail-hero__rating">
            <StarRating value={trail.avg_rating} size={22} />
            <span>{trail.rating_count ? `${formatNumber(trail.avg_rating)} / 5 (${trail.rating_count} ${plural(trail.rating_count, 'ocena', 'ocene', 'ocena')})` : 'Još nema ocena'}</span>
            <span>♥ {trail.favorite_count}</span>
          </div>
        </div>
      </section>

      <div className="trail-layout">
        <div>
          <section className="card">
            <h2>Osnovni podaci</h2>
            <dl className="facts">
              {facts.map(([k, v]) => (
                <div key={k}><dt>{k}</dt><dd>{v}</dd></div>
              ))}
            </dl>
            <div className="chips">
              {TRAIL_TAGS.map((t) => (
                <span key={t.key} className={`chip ${trail[t.key] ? 'chip--on' : 'chip--off'}`}>
                  {t.icon} {t.label}{trail[t.key] ? '' : ' – ne'}
                </span>
              ))}
            </div>
          </section>

          <section className="card">
            <h2>Opis rute po deonicama</h2>
            <ol className="route-steps">
              {trail.steps.map((s, i) => <li key={i}>{s}</li>)}
            </ol>
            <h3>Potrebna oprema</h3>
            <p className="pre-line">{trail.equipment}</p>
          </section>

          <HikeLogsSection trailId={trail.id} />

          <Comments trailId={trail.id}
            onCountChange={(d) => setTrail((t) => ({ ...t, comment_count: t.comment_count + d }))} />
        </div>

        <aside>
          <section className="card side-card">
            <div className="author-box">
              <Avatar user={trail.author} size={48} />
              <div>
                <div className="muted small">Autor staze</div>
                <Link to={`/authors/${trail.author.id}`}><strong>{trail.author.first_name} {trail.author.last_name}</strong></Link>
              </div>
            </div>
            <div className="muted small">Objavljeno {formatDateTime(trail.created_at)}</div>

            {trail.is_owner ? (
              <div className="row-actions">
                <Link to={`/trails/${trail.id}/edit`} className="btn btn--small">Izmeni stazu</Link>
                <button type="button" className="btn btn--small btn--danger" onClick={handleDelete}>Obriši</button>
              </div>
            ) : (
              <>
                <h3>Vaša ocena</h3>
                <StarRating value={trail.my_rating || 0} size={30} disabled={busy}
                  onRate={(v) => run(() => trailApi.rate(trail.id, v))} />
                <div className="muted small">{trail.my_rating ? `Ocenili ste ovu stazu sa ${trail.my_rating}.` : 'Kliknite na zvezdicu da ocenite.'}</div>
              </>
            )}

            <button type="button" className={`btn btn--block ${trail.is_favorite ? 'btn--outline' : ''}`} disabled={busy}
              onClick={() => run(() => (trail.is_favorite ? trailApi.removeFavorite(trail.id) : trailApi.addFavorite(trail.id)))}>
              {trail.is_favorite ? '♥ U omiljenim – ukloni' : '♡ Dodaj u omiljene'}
            </button>

            <button type="button" className={`btn btn--block ${trail.is_following ? 'btn--outline' : 'btn--follow'}`} disabled={busy}
              onClick={toggleFollow}>
              {trail.is_following ? '🔕 Prestani da pratiš' : '🔔 Prati stazu'}
            </button>
            <div className="muted small">
              Pratilaca: {trail.follower_count}. Pratioci dobijaju obaveštenje kada neko zabeleži novi prelazak.
            </div>
          </section>

          <WeatherCard trailId={trail.id} peakHeight={trail.highest_point_m} />
        </aside>
      </div>
    </div>
  );
}
