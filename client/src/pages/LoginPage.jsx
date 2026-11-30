import { useEffect, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { parseApiError } from '../api/http';
import FormField from '../components/FormField';
import { useAuth } from '../context/AuthContext';
import { validateLogin } from '../utils/validation';

function formatSeconds(total) {
  const m = Math.floor(total / 60);
  const s = total % 60;
  return `${m}:${String(s).padStart(2, '0')}`;
}

export default function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const [form, setForm] = useState({ email: location.state?.email || '', password: '' });
  const [errors, setErrors] = useState({});
  const [serverMessage, setServerMessage] = useState('');
  const [blockedFor, setBlockedFor] = useState(0);
  const [submitting, setSubmitting] = useState(false);
  const successMessage = location.state?.registered ? 'Registracija je uspešna. Sada se možete prijaviti.' : '';

  // Odbrojavanje dok traje blokada (podatak dolazi iz Redis-a preko servera)
  useEffect(() => {
    if (blockedFor <= 0) return undefined;
    const timer = setInterval(() => setBlockedFor((s) => Math.max(0, s - 1)), 1000);
    return () => clearInterval(timer);
  }, [blockedFor]);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setForm((f) => ({ ...f, [name]: value }));
    setErrors((er) => ({ ...er, [name]: undefined }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setServerMessage('');
    const clientErrors = validateLogin(form);
    setErrors(clientErrors);
    if (Object.keys(clientErrors).length) return;

    setSubmitting(true);
    try {
      await login(form.email.trim(), form.password);
      navigate('/', { replace: true });
    } catch (err) {
      const { message, errors: fieldErrors, data } = parseApiError(err);
      setServerMessage(message);
      setErrors(fieldErrors);
      if (data.retry_after) setBlockedFor(data.retry_after);
      setForm((f) => ({ ...f, password: '' }));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-page">
      <form className="card auth-card" onSubmit={handleSubmit} noValidate>
        <h1>Prijava</h1>
        <p className="muted">Dobrodošli nazad na platformu planinarskih staza.</p>

        {successMessage && !serverMessage && <div className="alert alert--success">{successMessage}</div>}
        {serverMessage && <div className="alert alert--error">{serverMessage}</div>}
        {blockedFor > 0 && (
          <div className="alert alert--warning">Ponovni pokušaj moguć za <strong>{formatSeconds(blockedFor)}</strong></div>
        )}

        <FormField label="Email" name="email" type="email" autoComplete="email"
          value={form.email} onChange={handleChange} error={errors.email} />
        <FormField label="Lozinka" name="password" type="password" autoComplete="current-password"
          value={form.password} onChange={handleChange} error={errors.password} />

        <button type="submit" className="btn btn--block" disabled={submitting || blockedFor > 0}>
          {submitting ? 'Prijavljivanje...' : 'Prijavi se'}
        </button>
        <p className="auth-card__footer">
          Nemate nalog? <Link to="/register">Registrujte se</Link>
        </p>
      </form>
    </div>
  );
}
