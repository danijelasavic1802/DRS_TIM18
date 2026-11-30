import { useCallback, useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { parseApiError } from '../api/http';
import { roleRequestApi, userApi } from '../api/userApi';
import Avatar from '../components/Avatar';
import FormField from '../components/FormField';
import { useAuth } from '../context/AuthContext';
import { useRealtimeEvent } from '../context/RealtimeContext';
import { useToast } from '../context/ToastContext';
import { GENDER_OPTIONS, ROLE_LABELS } from '../utils/constants';
import { formatDate, formatDateTime } from '../utils/format';
import { validatePasswordChange, validateProfile } from '../utils/validation';

const PROFILE_FIELDS = ['first_name', 'last_name', 'email', 'birth_date', 'gender', 'country', 'street', 'street_number'];
const MAX_IMAGE_MB = 5;

function pickProfile(user) {
  return Object.fromEntries(PROFILE_FIELDS.map((f) => [f, user[f] || '']));
}

/* ---------------- profilna slika ---------------- */
function ImageSection() {
  const { user, setUser } = useAuth();
  const { showToast } = useToast();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const inputRef = useRef(null);

  const handleFile = async (e) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file) return;
    setError('');
    if (!/^image\/(jpeg|png|webp|gif)$/.test(file.type)) {
      setError('Dozvoljeni formati slike su: JPG, PNG, WEBP i GIF.');
      return;
    }
    if (file.size > MAX_IMAGE_MB * 1024 * 1024) {
      setError(`Slika može imati najviše ${MAX_IMAGE_MB} MB.`);
      return;
    }
    setBusy(true);
    try {
      const data = await userApi.uploadImage(file);
      setUser(data.user);
      showToast({ title: data.message, kind: 'success', duration: 3000 });
    } catch (err) {
      setError(parseApiError(err).message);
    } finally {
      setBusy(false);
    }
  };

  const handleRemove = async () => {
    setBusy(true);
    try {
      const data = await userApi.deleteImage();
      setUser(data.user);
    } catch (err) {
      setError(parseApiError(err).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="card profile-header">
      <Avatar user={user} size={96} />
      <div className="profile-header__info">
        <h1>{user.first_name} {user.last_name}</h1>
        <p className="muted">
          <span className={`badge badge--${user.role.toLowerCase()}`}>{ROLE_LABELS[user.role]}</span>
          {' '}· član od {formatDate(user.created_at)}
        </p>
        <div className="row-actions">
          <input ref={inputRef} type="file" accept="image/jpeg,image/png,image/webp,image/gif" hidden onChange={handleFile} />
          <button type="button" className="btn btn--small" disabled={busy} onClick={() => inputRef.current.click()}>
            {busy ? 'Slanje...' : user.profile_image ? 'Promeni sliku' : 'Dodaj sliku'}
          </button>
          {user.profile_image && (
            <button type="button" className="btn btn--small btn--outline" disabled={busy} onClick={handleRemove}>Ukloni sliku</button>
          )}
          <Link to={`/authors/${user.id}`} className="btn btn--small btn--outline">👤 Moj javni profil</Link>
        </div>
        {error && <span className="field__error">{error}</span>}
      </div>
    </section>
  );
}

/* ---------------- licni podaci ---------------- */
function ProfileForm() {
  const { user, setUser } = useAuth();
  const { showToast } = useToast();
  const [form, setForm] = useState(() => pickProfile(user));
  const [errors, setErrors] = useState({});
  const [serverMessage, setServerMessage] = useState('');
  const [saving, setSaving] = useState(false);
  const today = new Date().toISOString().slice(0, 10);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setForm((f) => ({ ...f, [name]: value }));
    setErrors((er) => ({ ...er, [name]: undefined }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setServerMessage('');
    const clientErrors = validateProfile(form);
    setErrors(clientErrors);
    if (Object.keys(clientErrors).length) return;

    setSaving(true);
    try {
      const data = await userApi.updateProfile(form);
      setUser(data.user);
      setForm(pickProfile(data.user));
      showToast({ title: data.message, kind: 'success', duration: 3000 });
    } catch (err) {
      const { message, errors: fieldErrors } = parseApiError(err);
      setServerMessage(message);
      setErrors(fieldErrors);
    } finally {
      setSaving(false);
    }
  };

  const field = (name, label, props = {}) => (
    <FormField label={label} name={name} value={form[name]} onChange={handleChange} error={errors[name]} {...props} />
  );

  return (
    <form className="card" onSubmit={handleSubmit} noValidate>
      <h2>Lični podaci</h2>
      {serverMessage && <div className="alert alert--error">{serverMessage}</div>}
      <div className="grid-2">
        {field('first_name', 'Ime')}
        {field('last_name', 'Prezime')}
      </div>
      {field('email', 'Email', { type: 'email' })}
      <div className="grid-2">
        {field('birth_date', 'Datum rođenja', { type: 'date', max: today })}
        <FormField label="Pol" name="gender" error={errors.gender}>
          <select id="gender" name="gender" value={form.gender} onChange={handleChange}>
            {GENDER_OPTIONS.map((g) => <option key={g.value} value={g.value}>{g.label}</option>)}
          </select>
        </FormField>
      </div>
      {field('country', 'Država')}
      <div className="grid-street">
        {field('street', 'Ulica')}
        {field('street_number', 'Broj')}
      </div>
      <button type="submit" className="btn" disabled={saving}>{saving ? 'Čuvanje...' : 'Sačuvaj izmene'}</button>
    </form>
  );
}

/* ---------------- promena lozinke ---------------- */
function PasswordForm() {
  const { showToast } = useToast();
  const empty = { current_password: '', new_password: '', confirm_password: '' };
  const [form, setForm] = useState(empty);
  const [errors, setErrors] = useState({});
  const [saving, setSaving] = useState(false);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setForm((f) => ({ ...f, [name]: value }));
    setErrors((er) => ({ ...er, [name]: undefined }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    const clientErrors = validatePasswordChange(form);
    setErrors(clientErrors);
    if (Object.keys(clientErrors).length) return;

    setSaving(true);
    try {
      const data = await userApi.changePassword({
        current_password: form.current_password,
        new_password: form.new_password,
      });
      setForm(empty);
      showToast({ title: data.message, kind: 'success', duration: 3000 });
    } catch (err) {
      setErrors(parseApiError(err).errors);
    } finally {
      setSaving(false);
    }
  };

  return (
    <form className="card" onSubmit={handleSubmit} noValidate>
      <h2>Promena lozinke</h2>
      <FormField label="Trenutna lozinka" name="current_password" type="password" autoComplete="current-password"
        value={form.current_password} onChange={handleChange} error={errors.current_password} />
      <div className="grid-2">
        <FormField label="Nova lozinka" name="new_password" type="password" autoComplete="new-password"
          value={form.new_password} onChange={handleChange} error={errors.new_password} />
        <FormField label="Potvrda nove lozinke" name="confirm_password" type="password" autoComplete="new-password"
          value={form.confirm_password} onChange={handleChange} error={errors.confirm_password} />
      </div>
      <button type="submit" className="btn" disabled={saving}>{saving ? 'Čuvanje...' : 'Promeni lozinku'}</button>
    </form>
  );
}

/* ---------------- zahtev za ulogu autora ---------------- */
function AuthorRequestSection() {
  const { user } = useAuth();
  const { showToast } = useToast();
  const [requests, setRequests] = useState([]);
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);

  const load = useCallback(() => {
    roleRequestApi.mine().then(setRequests).catch(() => {}).finally(() => setLoading(false));
  }, []);

  useEffect(load, [load]);
  useRealtimeEvent('role_changed', load);

  if (user.role === 'ADMIN') return null;

  const latest = requests[0];

  const sendRequest = async () => {
    setSending(true);
    try {
      const data = await roleRequestApi.create();
      setRequests((list) => [data.request, ...list]);
      showToast({ title: data.message, kind: 'success', duration: 4000 });
    } catch (err) {
      showToast({ title: parseApiError(err).message, kind: 'error' });
    } finally {
      setSending(false);
    }
  };

  return (
    <section className="card">
      <h2>Uloga autora</h2>
      {loading && <p className="muted">Učitavanje...</p>}

      {!loading && user.role === 'AUTOR' && (
        <div className="alert alert--success">Vi ste autor i možete da objavljujete planinarske staze.</div>
      )}

      {!loading && user.role === 'PLANINAR' && (
        <>
          <p className="muted">
            Da biste objavljivali nove staze, potrebna vam je uloga autora. Zahtev odobrava administrator,
            a o odluci ćete biti obavešteni mejlom.
          </p>
          {latest?.status === 'NA_CEKANJU' && (
            <div className="alert alert--warning">
              Zahtev poslat {formatDateTime(latest.created_at)} čeka odluku administratora.
            </div>
          )}
          {latest?.status === 'ODBIJEN' && (
            <div className="alert alert--error">
              Poslednji zahtev je odbijen ({formatDateTime(latest.decided_at)}).<br />
              <strong>Razlog:</strong> {latest.rejection_reason}
            </div>
          )}
          {latest?.status !== 'NA_CEKANJU' && (
            <button type="button" className="btn" disabled={sending} onClick={sendRequest}>
              {sending ? 'Slanje...' : latest ? 'Pošalji novi zahtev' : 'Pošalji zahtev za ulogu autora'}
            </button>
          )}
        </>
      )}
    </section>
  );
}

export default function ProfilePage() {
  return (
    <div className="container">
      <ImageSection />
      <AuthorRequestSection />
      <ProfileForm />
      <PasswordForm />
    </div>
  );
}
