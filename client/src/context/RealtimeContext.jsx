import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react';
import { API_URL, TOKEN_KEY } from '../api/http';
import { useAuth } from './AuthContext';

// ws://localhost:5000/ws  (izvodi se iz adrese API-ja ako VITE_WS_URL nije zadat)
const WS_URL = import.meta.env.VITE_WS_URL
  || `${API_URL.replace(/^http/, 'ws').replace(/\/api\/?$/, '')}/ws`;

const RealtimeContext = createContext(null);

/**
 * Jedna WebSocket konekcija po prijavljenom korisniku.
 * Komponente se pretplacuju na dogadjaje preko useRealtimeEvent('tip', handler).
 */
export function RealtimeProvider({ children }) {
  const { user } = useAuth();
  const listeners = useRef(new Map());
  const [connected, setConnected] = useState(false);
  const userId = user?.id;

  useEffect(() => {
    if (!userId) return undefined;
    let socket;
    let reconnectTimer;
    let attempt = 0;
    let stopped = false;

    const connect = () => {
      const token = localStorage.getItem(TOKEN_KEY);
      if (!token || stopped) return;
      socket = new WebSocket(`${WS_URL}?token=${encodeURIComponent(token)}`);

      socket.onopen = () => {
        attempt = 0;
        setConnected(true);
      };
      socket.onmessage = (event) => {
        let message;
        try {
          message = JSON.parse(event.data);
        } catch {
          return;
        }
        (listeners.current.get(message.type) || []).forEach((handler) => handler(message.data));
      };
      socket.onclose = () => {
        setConnected(false);
        if (stopped) return;
        // ponovno povezivanje sa sve duzom pauzom (1s, 2s, 4s ... najvise 30s)
        attempt += 1;
        reconnectTimer = setTimeout(connect, Math.min(30000, 1000 * 2 ** (attempt - 1)));
      };
    };

    connect();
    const keepAlive = setInterval(() => {
      if (socket?.readyState === WebSocket.OPEN) socket.send('ping');
    }, 25000);

    return () => {
      stopped = true;
      clearTimeout(reconnectTimer);
      clearInterval(keepAlive);
      socket?.close();
      setConnected(false);
    };
  }, [userId]);

  const subscribe = useCallback((type, handler) => {
    if (!listeners.current.has(type)) listeners.current.set(type, new Set());
    listeners.current.get(type).add(handler);
    return () => listeners.current.get(type)?.delete(handler);
  }, []);

  const value = useMemo(() => ({ connected, subscribe }), [connected, subscribe]);
  return <RealtimeContext.Provider value={value}>{children}</RealtimeContext.Provider>;
}

export function useRealtime() {
  return useContext(RealtimeContext);
}

/** Poziva handler svaki put kada stigne dogadjaj zadatog tipa. */
export function useRealtimeEvent(type, handler) {
  const { subscribe } = useRealtime();
  const handlerRef = useRef(handler);
  handlerRef.current = handler;
  useEffect(() => subscribe(type, (data) => handlerRef.current(data)), [type, subscribe]);
}
