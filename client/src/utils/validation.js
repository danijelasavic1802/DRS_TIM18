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
