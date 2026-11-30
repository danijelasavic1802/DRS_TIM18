import { createContext, useCallback, useContext, useMemo, useState } from 'react';

const ToastContext = createContext(null);
let nextId = 1;

/** Kratka obavestenja u uglu ekrana (npr. novi zahtev, odobrena uloga). */
export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([]);

  const dismiss = useCallback((id) => setToasts((list) => list.filter((t) => t.id !== id)), []);

  const showToast = useCallback(({ title, message, kind = 'info', duration = 6000 }) => {
    const id = nextId++;
    setToasts((list) => [...list, { id, title, message, kind }]);
    setTimeout(() => dismiss(id), duration);
  }, [dismiss]);

  const value = useMemo(() => ({ showToast }), [showToast]);

  return (
    <ToastContext.Provider value={value}>
      {children}
      <div className="toasts">
        {toasts.map((t) => (
          <div key={t.id} className={`toast toast--${t.kind}`} role="status">
            <div>
              {t.title && <strong>{t.title}</strong>}
              {t.message && <p>{t.message}</p>}
            </div>
            <button type="button" className="toast__close" onClick={() => dismiss(t.id)} aria-label="Zatvori">×</button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast() {
  return useContext(ToastContext);
}
