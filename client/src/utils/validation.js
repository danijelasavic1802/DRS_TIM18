// Validacija na strani klijenta - ista pravila kao na serveru (engine/schemas)

const NAME_RE = /^\p{L}+(?:[ '\-]\p{L}+)*$/u;
const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
const STREET_NUMBER_RE = /^(?:\d{1,4}[A-Za-z]?(?:\/\d{1,4})?|bb|BB)$/;

function checkLength(value, min, max) {
  if (value.length < min) return `Mora imati bar ${min} karaktera.`;
  if (value.length > max) return `Može imati najviše ${max} karaktera.`;
  return null;
}

function checkName(value, min, max) {
  const v = value.trim();
  if (!v) return 'Polje je obavezno.';
  return checkLength(v, min, max) || (NAME_RE.test(v) ? null : 'Dozvoljena su samo slova, razmak i crtica.');
}

export function validateEmail(value) {
  const v = value.trim();
  if (!v) return 'Polje je obavezno.';
  if (v.length > 120 || !EMAIL_RE.test(v)) return 'Neispravna email adresa.';
  return null;
}

export function validatePassword(value) {
  if (!value) return 'Polje je obavezno.';
  if (value.length < 8) return 'Lozinka mora imati bar 8 karaktera.';
  if (value.length > 64) return 'Lozinka može imati najviše 64 karaktera.';
  if (!/\p{L}/u.test(value) || !/\d/.test(value)) return 'Lozinka mora sadržati bar jedno slovo i bar jednu cifru.';
  return null;
}

export function validateBirthDate(value) {
  if (!value) return 'Polje je obavezno.';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return 'Neispravan datum.';
  if (date > new Date()) return 'Datum rođenja ne može biti u budućnosti.';
  if (date.getFullYear() < 1900) return 'Unesite ispravan datum rođenja.';
  return null;
}

/** Vraca objekat { polje: poruka } samo za neispravna polja. */
export function validateRegister(form) {
  const errors = {
    first_name: checkName(form.first_name, 2, 50),
    last_name: checkName(form.last_name, 2, 50),
    email: validateEmail(form.email),
    password: validatePassword(form.password),
    confirm_password: !form.confirm_password
      ? 'Polje je obavezno.'
      : form.confirm_password !== form.password ? 'Lozinke se ne poklapaju.' : null,
    birth_date: validateBirthDate(form.birth_date),
    gender: form.gender ? null : 'Izaberite pol.',
    country: checkName(form.country, 2, 60),
    street: form.street.trim() ? checkLength(form.street.trim(), 2, 100) : 'Polje je obavezno.',
    street_number: !form.street_number.trim()
      ? 'Polje je obavezno.'
      : STREET_NUMBER_RE.test(form.street_number.trim()) ? null : 'Unesite ispravan broj (npr. 12, 12a, 12/3 ili bb).',
  };
  return Object.fromEntries(Object.entries(errors).filter(([, msg]) => msg));
}

export function validateLogin(form) {
  const errors = {
    email: validateEmail(form.email),
    password: form.password ? null : 'Polje je obavezno.',
  };
  return Object.fromEntries(Object.entries(errors).filter(([, msg]) => msg));
}

/** Izmena profila - ista pravila kao registracija, bez lozinke. */
export function validateProfile(form) {
  const { password, confirm_password: confirm, ...errors } = validateRegister({
    ...form, password: 'Planina1', confirm_password: 'Planina1',
  });
  return errors;
}

export function validatePasswordChange(form) {
  const errors = {
    current_password: form.current_password ? null : 'Polje je obavezno.',
    new_password: validatePassword(form.new_password)
      || (form.new_password === form.current_password ? 'Nova lozinka mora biti različita od trenutne.' : null),
    confirm_password: !form.confirm_password
      ? 'Polje je obavezno.'
      : form.confirm_password !== form.new_password ? 'Lozinke se ne poklapaju.' : null,
  };
  return Object.fromEntries(Object.entries(errors).filter(([, msg]) => msg));
}

export function validateRejectReason(reason) {
  const v = reason.trim();
  if (!v) return 'Unesite razlog odbijanja.';
  if (v.length < 5) return 'Razlog mora imati bar 5 karaktera.';
  if (v.length > 500) return 'Razlog može imati najviše 500 karaktera.';
  return null;
}

const MOUNTAIN_RE = /^\p{L}+(?:[ '\-.]\p{L}+)*$/u;

function checkNumber(value, min, max, integer = false) {
  if (value === '' || value === null || value === undefined) return 'Polje je obavezno.';
  const n = Number(String(value).replace(',', '.'));
  if (Number.isNaN(n)) return 'Unesite ispravan broj.';
  if (integer && !Number.isInteger(n)) return 'Unesite ceo broj.';
  if (n < min || n > max) return `Vrednost mora biti između ${min} i ${max}.`;
  return null;
}

/** Validacija forme za stazu (ista pravila kao engine/schemas/trail.py). */
export function validateTrail(form, hasImage) {
  const hours = Number(form.duration_hours || 0);
  const minutes = Number(form.duration_minutes || 0);
  const total = hours * 60 + minutes;
  const gMin = Number(form.group_min);
  const gMax = Number(form.group_max);
  const name = form.name.trim();
  const mountain = form.mountain_range.trim();
  const steps = form.steps.map((s) => s.trim());

  const errors = {
    name: !name ? 'Polje je obavezno.' : checkLength(name, 3, 150),
    mountain_range: !mountain ? 'Polje je obavezno.'
      : checkLength(mountain, 2, 80) || (MOUNTAIN_RE.test(mountain) ? null : 'Dozvoljena su samo slova, razmak i crtica.'),
    trail_type: form.trail_type ? null : 'Izaberite tip staze.',
    length_km: checkNumber(form.length_km, 0.1, 500),
    elevation_gain_m: checkNumber(form.elevation_gain_m, 0, 9000, true),
    highest_point_m: checkNumber(form.highest_point_m, 1, 8849, true),
    peak_latitude: checkNumber(form.peak_latitude, -90, 90),
    peak_longitude: checkNumber(form.peak_longitude, -180, 180),
    season: form.season ? null : 'Izaberite sezonu.',
    start_time_of_day: form.start_time_of_day ? null : 'Izaberite doba dana.',
    estimated_duration_min: (!Number.isInteger(hours) || !Number.isInteger(minutes) || hours < 0 || minutes < 0 || minutes > 59)
      ? 'Unesite cele sate i minute (0–59).'
      : total < 10 || total > 14 * 24 * 60 ? 'Trajanje mora biti između 10 minuta i 14 dana.' : null,
    difficulty: form.difficulty ? null : 'Izaberite težinu.',
    recommended_group_size: (!Number.isInteger(gMin) || !Number.isInteger(gMax) || gMin < 1 || gMax > 50 || gMin > gMax
      || form.group_min === '' || form.group_max === '')
      ? 'Unesite broj osoba od 1 do 50 (od – do).' : null,
    equipment: !form.equipment.trim() ? 'Polje je obavezno.' : checkLength(form.equipment.trim(), 2, 2000),
    steps: steps.length < 1 || steps.length > 30 ? 'Unesite od 1 do 30 deonica.'
      : steps.some((s) => s.length < 3) ? 'Svaka deonica mora imati opis od bar 3 karaktera.'
        : steps.some((s) => s.length > 1000) ? 'Opis deonice može imati najviše 1000 karaktera.' : null,
    image: hasImage ? null : 'Slika staze je obavezna.',
  };
  return Object.fromEntries(Object.entries(errors).filter(([, msg]) => msg));
}

export function validateComment(form) {
  const errors = {
    title: !form.title.trim() ? 'Polje je obavezno.' : checkLength(form.title.trim(), 2, 120),
    text: !form.text.trim() ? 'Polje je obavezno.' : checkLength(form.text.trim(), 2, 2000),
  };
  return Object.fromEntries(Object.entries(errors).filter(([, msg]) => msg));
}

export function validateHikeLog(form) {
  const hours = Number(form.hours || 0);
  const minutes = Number(form.minutes || 0);
  const total = hours * 60 + minutes;
  const today = new Date().toISOString().slice(0, 10);
  const errors = {
    hike_date: !form.hike_date ? 'Polje je obavezno.'
      : form.hike_date > today ? 'Datum prelaska ne može biti u budućnosti.'
        : form.hike_date < '1950-01-01' ? 'Unesite ispravan datum prelaska.' : null,
    duration_min: (form.hours === '' && form.minutes === '') ? 'Polje je obavezno.'
      : (!Number.isInteger(hours) || !Number.isInteger(minutes) || hours < 0 || minutes < 0 || minutes > 59)
        ? 'Unesite cele sate i minute (0–59).'
        : total < 1 || total > 14 * 24 * 60 ? 'Vreme mora biti između 1 minuta i 14 dana.' : null,
    distance_km: checkNumber(form.distance_km, 0.1, 500),
    weather: form.weather ? null : 'Izaberite vremenske uslove.',
  };
  return Object.fromEntries(Object.entries(errors).filter(([, msg]) => msg));
}
