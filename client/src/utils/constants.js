export const ROLES = {
  PLANINAR: 'PLANINAR',
  AUTOR: 'AUTOR',
  ADMIN: 'ADMIN',
};

export const ROLE_LABELS = {
  PLANINAR: 'Planinar',
  AUTOR: 'Autor',
  ADMIN: 'Administrator',
};

export const GENDER_OPTIONS = [
  { value: 'M', label: 'Muški' },
  { value: 'Z', label: 'Ženski' },
];

export const GENDER_LABELS = { M: 'Muški', Z: 'Ženski' };

export const TRAIL_TYPES = [
  { value: 'KRUZNA', label: 'Kružna' },
  { value: 'JEDNOSMERNA', label: 'Jednosmerna' },
  { value: 'USPON_NA_VRH', label: 'Uspon na vrh' },
  { value: 'GREBENSKA', label: 'Grebenska' },
  { value: 'UZ_REKU', label: 'Staza uz reku' },
];

export const DIFFICULTIES = [
  { value: 'LAKA', label: 'Laka' },
  { value: 'SREDNJA', label: 'Srednja' },
  { value: 'ZAHTEVNA', label: 'Zahtevna' },
];

export const SEASONS = [
  { value: 'PROLECE', label: 'Proleće' },
  { value: 'LETO', label: 'Leto' },
  { value: 'JESEN', label: 'Jesen' },
  { value: 'ZIMA', label: 'Zima' },
  { value: 'CELA_GODINA', label: 'Cela godina' },
];

export const TIMES_OF_DAY = [
  { value: 'RANO_JUTRO', label: 'Rano jutro (pre 7h)' },
  { value: 'JUTRO', label: 'Jutro (7–10h)' },
  { value: 'PODNE', label: 'Oko podneva' },
  { value: 'POPODNE', label: 'Popodne' },
];

export const TRAIL_TAGS = [
  { key: 'is_marked', label: 'Markirana staza', icon: '🪧' },
  { key: 'has_water_source', label: 'Izvor vode na stazi', icon: '💧' },
  { key: 'has_mountain_hut', label: 'Planinarski dom na stazi', icon: '🏠' },
  { key: 'kid_friendly', label: 'Pogodno za decu', icon: '👨‍👧' },
  { key: 'pets_allowed', label: 'Dozvoljeni kućni ljubimci', icon: '🐕' },
];

export const MOUNTAIN_SUGGESTIONS = [
  'Stara planina', 'Kopaonik', 'Tara', 'Zlatibor', 'Rtanj', 'Suva planina', 'Šar planina', 'Golija',
  'Fruška gora', 'Maljen', 'Rudnik', 'Zlatar', 'Besna Kobila', 'Prokletije', 'Durmitor',
];

export const labelOf = (list, value) => list.find((x) => x.value === value)?.label || value;

export const WEATHER = [
  { value: 'SUNCANO', label: 'Sunčano', icon: '☀️' },
  { value: 'OBLACNO', label: 'Oblačno', icon: '☁️' },
  { value: 'KISA', label: 'Kiša', icon: '🌧️' },
  { value: 'SNEG', label: 'Sneg', icon: '❄️' },
  { value: 'MAGLA', label: 'Magla', icon: '🌫️' },
];
