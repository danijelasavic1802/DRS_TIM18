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
