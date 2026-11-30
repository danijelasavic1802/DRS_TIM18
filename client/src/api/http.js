import axios from 'axios';

export const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:5000/api';
export const TOKEN_KEY = 'drs_token';

const http = axios.create({ baseURL: API_URL });

// Svaki zahtev automatski dobija JWT token (ako je korisnik prijavljen)
http.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_KEY);
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Ako server vrati 401 na zasticenoj ruti (istekao/opozvan token) - odjavi korisnika
http.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response?.status;
    const url = error.config?.url || '';
    const isAuthCall = url.includes('/auth/login') || url.includes('/auth/register');
    if (status === 401 && !isAuthCall && localStorage.getItem(TOKEN_KEY)) {
      localStorage.removeItem(TOKEN_KEY);
      window.dispatchEvent(new Event('auth:expired'));
    }
    return Promise.reject(error);
  },
);

/** Izvlaci poruku i greske po poljima iz odgovora servera. */
export function parseApiError(error) {
  if (!error.response) {
    return { message: 'Server nije dostupan. Proverite da li je Engine pokrenut.', errors: {}, data: {} };
  }
  const data = error.response.data || {};
  const errors = {};
  Object.entries(data.errors || {}).forEach(([field, messages]) => {
    errors[field] = Array.isArray(messages) ? messages[0] : String(messages);
  });
  return { message: data.message || 'Doslo je do greske.', errors, data, status: error.response.status };
}

export default http;
