import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { parseApiError } from '../api/http';
import { trailApi } from '../api/trailApi';
import FormField from '../components/FormField';
import ImagePicker from '../components/ImagePicker';
import { useToast } from '../context/ToastContext';
import {
  DIFFICULTIES, MOUNTAIN_SUGGESTIONS, SEASONS, TIMES_OF_DAY, TRAIL_TAGS, TRAIL_TYPES,
} from '../utils/constants';
import { mediaUrl } from '../utils/format';
import { validateTrail } from '../utils/validation';

const EMPTY = {
  name: '', mountain_range: '', trail_type: '', length_km: '', elevation_gain_m: '', highest_point_m: '',
  peak_latitude: '', peak_longitude: '', season: '', start_time_of_day: '', duration_hours: '', duration_minutes: '0',
  difficulty: '', group_min: '2', group_max: '8', equipment: '', steps: [''],
  is_marked: false, has_water_source: false, has_mountain_hut: false, kid_friendly: false, pets_allowed: false,
};

function fromTrail(t) {
  const [gMin, gMax] = t.recommended_group_size.split('-');
  return {
    ...EMPTY,
    ...Object.fromEntries(Object.keys(EMPTY).filter((k) => k in t).map((k) => [k, t[k] ?? ''])),
    length_km: String(t.length_km),
    elevation_gain_m: String(t.elevation_gain_m),
    highest_point_m: String(t.highest_point_m),
    peak_latitude: String(t.peak_latitude),
    peak_longitude: String(t.peak_longitude),
    duration_hours: String(Math.floor(t.estimated_duration_min / 60)),
    duration_minutes: String(t.estimated_duration_min % 60),
    group_min: gMin,
    group_max: gMax || gMin,
    steps: t.steps.length ? t.steps : [''],
  };
}

function toPayload(form) {
  const num = (v) => String(v).replace(',', '.').trim();
  const gMin = Number(form.group_min);
  const gMax = Number(form.group_max);
  return {
    name: form.name.trim(),
    mountain_range: form.mountain_range.trim(),
    trail_type: form.trail_type,
    length_km: num(form.length_km),
    elevation_gain_m: num(form.elevation_gain_m),
    highest_point_m: num(form.highest_point_m),
    peak_latitude: num(form.peak_latitude),
    peak_longitude: num(form.peak_longitude),
    season: form.season,
    start_time_of_day: form.start_time_of_day,
    estimated_duration_min: Number(form.duration_hours || 0) * 60 + Number(form.duration_minutes || 0),
    difficulty: form.difficulty,
    recommended_group_size: gMin === gMax ? String(gMin) : `${gMin}-${gMax}`,
    equipment: form.equipment.trim(),
    steps: form.steps.map((s) => s.trim()),
    ...Object.fromEntries(TRAIL_TAGS.map((t) => [t.key, form[t.key]])),
  };
}

export default function TrailFormPage() {
  const { id } = useParams();
  const editing = Boolean(id);
  const navigate = useNavigate();
  const { showToast } = useToast();

  const [form, setForm] = useState(EMPTY);
  const [imageFile, setImageFile] = useState(null);
  const [currentImage, setCurrentImage] = useState(null);
  const [errors, setErrors] = useState({});
  const [serverMessage, setServerMessage] = useState('');
  const [saving, setSaving] = useState(false);
  const [loading, setLoading] = useState(editing);

  useEffect(() => {
    if (!editing) return;
    trailApi.get(id)
      .then((t) => {
        if (!t.is_owner) {
          showToast({ title: 'Stazu može da menja samo njen autor.', kind: 'error' });
          navigate(`/trails/${id}`, { replace: true });
          return;
        }
        setForm(fromTrail(t));
        setCurrentImage(mediaUrl(t.image));
      })
      .catch(() => navigate('/trails', { replace: true }))
      .finally(() => setLoading(false));
  }, [editing, id, navigate, showToast]);

  const set = (name, value) => {
    setForm((f) => ({ ...f, [name]: value }));
    setErrors((er) => ({ ...er, [name]: undefined }));
  };
  const handleChange = (e) => {
    const { name, value, type, checked } = e.target;
    set(name, type === 'checkbox' ? checked : value);
    if (name.startsWith('duration')) setErrors((er) => ({ ...er, estimated_duration_min: undefined }));
    if (name.startsWith('group')) setErrors((er) => ({ ...er, recommended_group_size: undefined }));
  };

  // ---- deonice ----
  const setStep = (index, value) => set('steps', form.steps.map((s, i) => (i === index ? value : s)));
  const addStep = () => set('steps', [...form.steps, '']);
  const removeStep = (index) => set('steps', form.steps.filter((_, i) => i !== index));
  const moveStep = (index, delta) => {
    const steps = [...form.steps];
    const target = index + delta;
    [steps[index], steps[target]] = [steps[target], steps[index]];
    set('steps', steps);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setServerMessage('');
    const clientErrors = validateTrail(form, Boolean(imageFile || currentImage));
    setErrors(clientErrors);
    if (Object.keys(clientErrors).length) {
      setServerMessage('Proverite označena polja.');
      return;
    }
    setSaving(true);
    try {
      const data = editing
        ? await trailApi.update(id, toPayload(form), imageFile)
        : await trailApi.create(toPayload(form), imageFile);
      showToast({ title: data.message, kind: 'success', duration: 3000 });
      navigate(`/trails/${data.trail.id}`);
    } catch (err) {
      const { message, errors: fieldErrors } = parseApiError(err);
      setServerMessage(message);
      setErrors(fieldErrors);
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <div className="page-loading">Učitavanje...</div>;

  const field = (name, label, props = {}) => (
    <FormField label={label} name={name} value={form[name]} onChange={handleChange} error={errors[name]} {...props} />
  );
  const select = (name, label, options, placeholder) => (
    <FormField label={label} name={name} error={errors[name]}>
      <select id={name} name={name} value={form[name]} onChange={handleChange}>
        <option value="">{placeholder}</option>
        {options.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
      </select>
    </FormField>
  );

  return (
    <div className="container">
      <form className="card trail-form" onSubmit={handleSubmit} noValidate>
        <h1>{editing ? 'Izmena staze' : 'Nova planinarska staza'}</h1>
        {serverMessage && <div className="alert alert--error">{serverMessage}</div>}

        <h2>Osnovno</h2>
        {field('name', 'Naziv staze', { placeholder: 'npr. Stara planina – uspon na Midžor sa Babinog zuba' })}
        <div className="grid-2">
          {field('mountain_range', 'Planinski masiv', { list: 'mountains', placeholder: 'npr. Kopaonik' })}
          {select('trail_type', 'Tip staze', TRAIL_TYPES, '-- izaberite --')}
        </div>
        <datalist id="mountains">
          {MOUNTAIN_SUGGESTIONS.map((m) => <option key={m} value={m} />)}
        </datalist>
        <div className="grid-3">
          {select('difficulty', 'Težina', DIFFICULTIES, '-- izaberite --')}
          {select('season', 'Preporučena sezona', SEASONS, '-- izaberite --')}
          {select('start_time_of_day', 'Doba dana za polazak', TIMES_OF_DAY, '-- izaberite --')}
        </div>

        <h2>Brojke</h2>
        <div className="grid-3">
          {field('length_km', 'Dužina staze (km)', { inputMode: 'decimal', placeholder: '12.5' })}
          {field('elevation_gain_m', 'Ukupan uspon (m)', { inputMode: 'numeric', placeholder: '850' })}
          {field('highest_point_m', 'Najviša tačka (m n.v.)', { inputMode: 'numeric', placeholder: '2169' })}
        </div>
        <div className="grid-2">
          <FormField label="Procenjeno trajanje" name="duration_hours" error={errors.estimated_duration_min}>
            <div className="inline-inputs">
              <input id="duration_hours" name="duration_hours" inputMode="numeric" value={form.duration_hours} onChange={handleChange} placeholder="5" />
              <span>h</span>
              <input name="duration_minutes" inputMode="numeric" value={form.duration_minutes} onChange={handleChange} placeholder="30" />
              <span>min</span>
            </div>
          </FormField>
          <FormField label="Preporučena veličina grupe" name="group_min" error={errors.recommended_group_size}>
            <div className="inline-inputs">
              <span>od</span>
              <input id="group_min" name="group_min" inputMode="numeric" value={form.group_min} onChange={handleChange} />
              <span>do</span>
              <input name="group_max" inputMode="numeric" value={form.group_max} onChange={handleChange} />
              <span>osoba</span>
            </div>
          </FormField>
        </div>

        <h2>Najviša tačka – koordinate</h2>
        <p className="hint">Obavezno za vremensku prognozu na vrhu. Koordinate možete pročitati npr. na OpenStreetMap-u (desni klik na vrh → „Prikaži adresu“).</p>
        <div className="grid-2">
          {field('peak_latitude', 'Geografska širina', { inputMode: 'decimal', placeholder: '43.394722' })}
          {field('peak_longitude', 'Geografska dužina', { inputMode: 'decimal', placeholder: '22.677500' })}
        </div>
        {form.peak_latitude && form.peak_longitude && !errors.peak_latitude && !errors.peak_longitude && (
          <a className="small" target="_blank" rel="noreferrer"
            href={`https://www.openstreetmap.org/?mlat=${form.peak_latitude}&mlon=${form.peak_longitude}#map=14/${form.peak_latitude}/${form.peak_longitude}`}>
            Proveri tačku na mapi ↗
          </a>
        )}

        <h2>Opis rute po deonicama</h2>
        <ol className="steps-editor">
          {form.steps.map((step, i) => (
            // eslint-disable-next-line react/no-array-index-key
            <li key={i}>
              <textarea rows={2} value={step} placeholder={`Deonica ${i + 1}, npr. Babin zub – Ravni sinjac, 3 km, blag uspon`}
                onChange={(e) => setStep(i, e.target.value)} />
              <div className="steps-editor__actions">
                <button type="button" title="Gore" disabled={i === 0} onClick={() => moveStep(i, -1)}>↑</button>
                <button type="button" title="Dole" disabled={i === form.steps.length - 1} onClick={() => moveStep(i, 1)}>↓</button>
                <button type="button" title="Ukloni" disabled={form.steps.length === 1} onClick={() => removeStep(i)}>✕</button>
              </div>
            </li>
          ))}
        </ol>
        {errors.steps && <span className="field__error">{errors.steps}</span>}
        <button type="button" className="btn btn--small btn--outline" disabled={form.steps.length >= 30} onClick={addStep}>+ Dodaj deonicu</button>

        <h2>Oprema i oznake</h2>
        <FormField label="Potrebna oprema" name="equipment" error={errors.equipment}>
          <textarea id="equipment" name="equipment" rows={3} value={form.equipment} onChange={handleChange}
            placeholder="npr. planinarske cipele, štapovi, 2 l vode, kabanica, čeona lampa" />
        </FormField>
        <div className="tag-checks">
          {TRAIL_TAGS.map((t) => (
            <label key={t.key} className={`tag-check ${form[t.key] ? 'tag-check--on' : ''}`}>
              <input type="checkbox" name={t.key} checked={form[t.key]} onChange={handleChange} />
              {t.icon} {t.label}
            </label>
          ))}
        </div>

        <h2>Slika staze</h2>
        <ImagePicker file={imageFile} currentUrl={currentImage} label="" error={errors.image}
          onChange={(f) => { setImageFile(f); setErrors((er) => ({ ...er, image: undefined })); }} />

        <div className="row-actions form-footer">
          <button type="submit" className="btn" disabled={saving}>
            {saving ? 'Čuvanje...' : editing ? 'Sačuvaj izmene' : 'Objavi stazu'}
          </button>
          <Link to={editing ? `/trails/${id}` : '/trails'} className="btn btn--outline">Odustani</Link>
        </div>
      </form>
    </div>
  );
}
