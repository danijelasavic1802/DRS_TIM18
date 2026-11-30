// WMO kodovi vremena koje vraca Open-Meteo -> opis na srpskom i ikonica
const CODES = {
  0: ['Vedro', '☀️'],
  1: ['Pretežno vedro', '🌤️'],
  2: ['Delimično oblačno', '⛅'],
  3: ['Oblačno', '☁️'],
  45: ['Magla', '🌫️'],
  48: ['Magla sa injem', '🌫️'],
  51: ['Slaba rosulja', '🌦️'],
  53: ['Rosulja', '🌦️'],
  55: ['Jaka rosulja', '🌧️'],
  56: ['Ledena rosulja', '🌧️'],
  57: ['Jaka ledena rosulja', '🌧️'],
  61: ['Slaba kiša', '🌦️'],
  63: ['Kiša', '🌧️'],
  65: ['Jaka kiša', '🌧️'],
  66: ['Ledena kiša', '🌧️'],
  67: ['Jaka ledena kiša', '🌧️'],
  71: ['Slab sneg', '🌨️'],
  73: ['Sneg', '❄️'],
  75: ['Jak sneg', '❄️'],
  77: ['Snežna zrnca', '🌨️'],
  80: ['Slabi pljuskovi', '🌦️'],
  81: ['Pljuskovi', '🌧️'],
  82: ['Jaki pljuskovi', '⛈️'],
  85: ['Snežni pljuskovi', '🌨️'],
  86: ['Jaki snežni pljuskovi', '❄️'],
  95: ['Grmljavina', '⛈️'],
  96: ['Grmljavina sa gradom', '⛈️'],
  99: ['Jaka grmljavina sa gradom', '⛈️'],
};

export function weatherInfo(code) {
  const [label, icon] = CODES[code] || ['Nepoznato', '🌡️'];
  return { label, icon };
}

export function formatVisibility(meters) {
  if (meters == null) return 'nije dostupno';
  return meters >= 1000 ? `${(meters / 1000).toLocaleString('sr-RS', { maximumFractionDigits: 1 })} km` : `${Math.round(meters)} m`;
}

const DAYS = ['nedelja', 'ponedeljak', 'utorak', 'sreda', 'četvrtak', 'petak', 'subota'];

export function dayName(isoDate) {
  const d = new Date(`${isoDate}T12:00:00`);
  return `${DAYS[d.getDay()]} ${d.getDate()}.${d.getMonth() + 1}.`;
}
