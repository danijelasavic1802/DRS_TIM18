import { useState } from 'react';
import { parseApiError } from '../api/http';
import { logApi } from '../api/trailApi';
import { useToast } from '../context/ToastContext';
import { WEATHER } from '../utils/constants';
import { mediaUrl } from '../utils/format';
import { validateHikeLog } from '../utils/validation';
import FormField from './FormField';
import ImagePicker from './ImagePicker';

function initialForm(log) {
  if (!log) {
    return { hike_date: new Date().toISOString().slice(0, 10), hours: '', minutes: '', distance_km: '', weather: '' };
  }
  return {
    hike_date: log.hike_date,
    hours: String(Math.floor(log.duration_min / 60)),
    minutes: String(log.duration_min % 60),
    distance_km: String(log.distance_km),
    weather: log.weather,
  };
}

/** Forma za belezenje novog prelaska ili izmenu postojeceg zapisa. */
export default function HikeLogForm({ trailId, log, onSaved, onCancel }) {
  const { showToast } = useToast();
  const [form, setForm] = useState(() => initialForm(log));
  const [imageFile, setImageFile] = useState(null);
  const [removeImage, setRemoveImage] = useState(false);
  const [errors, setErrors] = useState({});
  const [saving, setSaving] = useState(false);
  const today = new Date().toISOString().slice(0, 10);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setForm((f) => ({ ...f, [name]: value }));
    const errKey = name === 'hours' || name === 'minutes' ? 'duration_min' : name;
    setErrors((er) => ({ ...er, [errKey]: undefined }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    const clientErrors = validateHikeLog(form);
    setErrors(clientErrors);
    if (Object.keys(clientErrors).length) return;

    const payload = {
      hike_date: form.hike_date,
      duration_min: Number(form.hours || 0) * 60 + Number(form.minutes || 0),
      distance_km: String(form.distance_km).replace(',', '.'),
      weather: form.weather,
    };
    setSaving(true);
    try {
      const data = log
        ? await logApi.update(log.id, payload, imageFile, removeImage)
        : await logApi.create(trailId, payload, imageFile);
      showToast({ title: data.message, kind: 'success', duration: 3500 });
      onSaved(data.log);
      if (!log) {
        setForm(initialForm(null));
        setImageFile(null);
      }
    } catch (err) {
      const parsed = parseApiError(err);
      setErrors(parsed.errors);
      if (!Object.keys(parsed.errors).length) showToast({ title: parsed.message, kind: 'error' });
    } finally {
      setSaving(false);
    }
  };

  const currentImage = log?.image && !removeImage ? mediaUrl(log.image) : null;

  return (
    <form className="log-form" onSubmit={handleSubmit} noValidate>
      <div className="grid-4">
        <FormField label="Datum prelaska" name="hike_date" type="date" max={today}
          value={form.hike_date} onChange={handleChange} error={errors.hike_date} />
        <FormField label="Vreme prelaska" name="hours" error={errors.duration_min}>
          <div className="inline-inputs">
            <input id="hours" name="hours" inputMode="numeric" placeholder="5" value={form.hours} onChange={handleChange} />
            <span>h</span>
            <input name="minutes" inputMode="numeric" placeholder="30" value={form.minutes} onChange={handleChange} />
            <span>min</span>
          </div>
        </FormField>
        <FormField label="Pređena distanca (km)" name="distance_km" inputMode="decimal" placeholder="12.4"
          value={form.distance_km} onChange={handleChange} error={errors.distance_km} />
        <FormField label="Vremenski uslovi" name="weather" error={errors.weather}>
          <select id="weather" name="weather" value={form.weather} onChange={handleChange}>
            <option value="">-- izaberite --</option>
            {WEATHER.map((w) => <option key={w.value} value={w.value}>{w.icon} {w.label}</option>)}
          </select>
        </FormField>
      </div>
      <ImagePicker file={imageFile} currentUrl={currentImage} onChange={setImageFile}
        label="Slika sa staze (opciono)" buttonText="Dodaj sliku" error={errors.image} />
      {log?.image && !imageFile && (
        <label className="small checkbox-line">
          <input type="checkbox" checked={removeImage} onChange={(e) => setRemoveImage(e.target.checked)} /> Ukloni postojeću sliku
        </label>
      )}
      <div className="row-actions">
        <button type="submit" className="btn" disabled={saving}>
          {saving ? 'Čuvanje...' : log ? 'Sačuvaj izmene' : 'Zabeleži prelazak'}
        </button>
        {onCancel && <button type="button" className="btn btn--outline" onClick={onCancel}>Odustani</button>}
      </div>
    </form>
  );
}
