import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { authApi } from '../api/authApi';
import { parseApiError } from '../api/http';
import FormField from '../components/FormField';
import { GENDER_OPTIONS } from '../utils/constants';
import { validateRegister } from '../utils/validation';

const EMPTY_FORM = {
  first_name: '',
  last_name: '',
  email: '',
  password: '',
  confirm_password: '',
  birth_date: '',
  gender: '',
  country: '',
  street: '',
  street_number: '',
};

export default function RegisterPage() {
  const navigate = useNavigate();
  const [form, setForm] = useState(EMPTY_FORM);
  const [errors, setErrors] = useState({});
  const [serverMessage, setServerMessage] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const today = new Date().toISOString().slice(0, 10);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setForm((f) => ({ ...f, [name]: value }));
    setErrors((er) => ({ ...er, [name]: undefined }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setServerMessage('');
    const clientErrors = validateRegister(form);
    setErrors(clientErrors);
    if (Object.keys(clientErrors).length) return;

    const { confirm_password: _ignored, ...payload } = form;
    setSubmitting(true);
    try {
      await authApi.register(payload);
      navigate('/login', { state: { registered: true, email: form.email.trim().toLowerCase() } });
    } catch (err) {
      const { message, errors: fieldErrors } = parseApiError(err);
      setServerMessage(message);
      setErrors(fieldErrors);
    } finally {
      setSubmitting(false);
    }
  };

  const field = (name, label, props = {}) => (
    <FormField label={label} name={name} value={form[name]} onChange={handleChange} error={errors[name]} {...props} />
  );

  return (
    <div className="auth-page">
      <form className="card auth-card auth-card--wide" onSubmit={handleSubmit} noValidate>
        <h1>Registracija</h1>
        <p className="muted">Napravite nalog. Svaki novi korisnik dobija ulogu planinara.</p>
        {serverMessage && <div className="alert alert--error">{serverMessage}</div>}

        <div className="grid-2">
          {field('first_name', 'Ime', { autoComplete: 'given-name' })}
          {field('last_name', 'Prezime', { autoComplete: 'family-name' })}
        </div>
        {field('email', 'Email', { type: 'email', autoComplete: 'email' })}
        <div className="grid-2">
          {field('password', 'Lozinka', { type: 'password', autoComplete: 'new-password' })}
          {field('confirm_password', 'Potvrda lozinke', { type: 'password', autoComplete: 'new-password' })}
        </div>
        <p className="hint">Lozinka: najmanje 8 karaktera, bar jedno slovo i jedna cifra.</p>

        <div className="grid-2">
          {field('birth_date', 'Datum rođenja', { type: 'date', max: today })}
          <FormField label="Pol" name="gender" error={errors.gender}>
            <select id="gender" name="gender" value={form.gender} onChange={handleChange}>
              <option value="">-- izaberite --</option>
              {GENDER_OPTIONS.map((g) => (
                <option key={g.value} value={g.value}>{g.label}</option>
              ))}
            </select>
          </FormField>
        </div>

        {field('country', 'Država', { autoComplete: 'country-name' })}
        <div className="grid-street">
          {field('street', 'Ulica', { autoComplete: 'address-line1' })}
          {field('street_number', 'Broj')}
        </div>

        <button type="submit" className="btn btn--block" disabled={submitting}>
          {submitting ? 'Slanje...' : 'Registruj se'}
        </button>
        <p className="auth-card__footer">
          Već imate nalog? <Link to="/login">Prijavite se</Link>
        </p>
      </form>
    </div>
  );
}
