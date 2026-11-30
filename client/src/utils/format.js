import { API_URL } from '../api/http';

/** Puna adresa slike koju cuva Engine (npr. 'profiles/ab12.jpg'). */
export function mediaUrl(path) {
  return path ? `${API_URL}/uploads/${path}` : null;
}

// Engine vraca UTC vreme bez oznake zone - dodajemo 'Z' da bi se prikazalo po lokalnom vremenu
function parse(value) {
  if (!value) return null;
  const text = /[zZ]|[+-]\d\d:\d\d$/.test(value) || value.length <= 10 ? value : `${value}Z`;
  return new Date(text);
}

export function formatDate(value) {
  const d = parse(value);
  return d ? d.toLocaleDateString('sr-RS') : '';
}

export function formatDateTime(value) {
  const d = parse(value);
  return d ? d.toLocaleString('sr-RS', { dateStyle: 'short', timeStyle: 'short' }) : '';
}

export function initials(user) {
  return `${user?.first_name?.[0] || ''}${user?.last_name?.[0] || ''}`.toUpperCase();
}

export function formatDuration(minutes) {
  if (minutes == null) return '';
  const h = Math.floor(minutes / 60);
  const m = minutes % 60;
  if (!h) return `${m} min`;
  return m ? `${h} h ${m} min` : `${h} h`;
}

export function formatNumber(value, decimals = 1) {
  return Number(value).toLocaleString('sr-RS', { maximumFractionDigits: decimals });
}

/** Srpska mnozina: plural(2, 'prelazak', 'prelaska', 'prelazaka') -> 'prelaska' */
export function plural(n, one, few, many) {
  if (n % 10 === 1 && n % 100 !== 11) return one;
  if (n % 10 >= 2 && n % 10 <= 4 && !(n % 100 >= 12 && n % 100 <= 14)) return few;
  return many;
}
