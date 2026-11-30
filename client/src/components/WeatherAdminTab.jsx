import { useCallback, useEffect, useState } from 'react';
import { parseApiError } from '../api/http';
import { weatherApi } from '../api/trailApi';
import { useToast } from '../context/ToastContext';

const STATE_CLASS = { ZATVOREN: 'closed', OTVOREN: 'open', POLUOTVOREN: 'half' };
const STATE_HELP = {
  ZATVOREN: 'Pozivi idu ka API-ju, a uzastopne greške i timeout-i se broje.',
  OTVOREN: 'Pozivi ka API-ju su obustavljeni. Odmah se vraća rezervna kopija iz keša.',
  POLUOTVOREN: 'Pauza je istekla. Sledeći zahtev je probni poziv: uspeh zatvara breaker, neuspeh ga ponovo otvara.',
};

/** Administrator: kes prognoze, circuit breaker i provera nevremena. */
export default function WeatherAdminTab() {
  const { showToast } = useToast();
  const [status, setStatus] = useState(null);

  const load = useCallback(() => {
    weatherApi.status().then(setStatus).catch(() => {});
  }, []);

  // stanje se osvezava svake 2 sekunde dok je tab otvoren (vidi se odbrojavanje otvorenog breaker-a)
  useEffect(() => {
    load();
    const timer = setInterval(load, 2000);
    return () => clearInterval(timer);
  }, [load]);

  const run = async (action) => {
    try {
      const data = await action();
      showToast({ title: data.message, kind: 'success', duration: 4000 });
      load();
    } catch (err) {
      showToast({ title: parseApiError(err).message, kind: 'error' });
    }
  };

  if (!status) return <p className="muted">Učitavanje...</p>;
  const b = status.breaker;
  const s = status.settings;

  return (
    <>
      <div className="weather-admin">
        <div className={`breaker breaker--${STATE_CLASS[b.state] || 'closed'}`}>
          <div className="muted small">Circuit breaker (stanje u Redis-u)</div>
          <div className="breaker__state">{b.state}</div>
          <div className="small">{STATE_HELP[b.state]}</div>
          <div className="breaker__facts">
            <span>Uzastopne greške: <strong>{b.failures} / {b.threshold}</strong></span>
            {b.state === 'OTVOREN' && <span>Ponovni pokušaj za: <strong>{b.open_ttl} s</strong></span>}
          </div>
        </div>
        <div className="stats stats--compact">
          <div className="stat"><span>{status.cache_entries}</span>sveža prognoza u kešu (TTL {s.cache_ttl / 60} min)</div>
          <div className="stat"><span>{status.backup_entries}</span>rezervnih kopija (TTL {s.backup_ttl / 3600} h)</div>
          <div className="stat"><span>{status.followed_trails}</span>staza sa pratiocima</div>
          <div className="stat"><span>{status.sent_alerts}</span>poslatih upozorenja (24 h)</div>
        </div>
      </div>

      <h3>Provera nevremena</h3>
      <p className="muted small">
        Worker proces proverava prognozu na svakih {Math.round(s.check_interval / 60)} min, za staze koje imaju bar jednog pratioca.
        Pragovi: vetar iznad {s.wind_kmh} km/h, padavine iznad {s.precip_mm_hour} mm/h ili {s.precip_mm_24h} mm za 24 h, i grmljavina.
      </p>
      <div className="row-actions">
        <button type="button" className="btn btn--small" onClick={() => run(weatherApi.checkNow)}>⛈️ Pokreni proveru odmah</button>
      </div>

      <h3>Testiranje otpornosti</h3>
      <p className="muted small">
        Služi za demonstraciju: simulacija se ponaša kao da vremenski API ne odgovara (timeout),
        pa breaker posle {b.threshold} grešaka prelazi u stanje OTVOREN.
      </p>
      <div className="row-actions">
        <button type="button" className={`btn btn--small ${status.simulate_outage ? 'btn--danger' : 'btn--outline'}`}
          onClick={() => run(() => weatherApi.simulateOutage(!status.simulate_outage))}>
          {status.simulate_outage ? '🔴 Simulacija nedostupnosti je UKLJUČENA – isključi' : 'Simuliraj nedostupnost API-ja'}
        </button>
        <button type="button" className="btn btn--small btn--outline" onClick={() => run(weatherApi.clearCache)}>
          Obriši svež keš prognoze
        </button>
      </div>
    </>
  );
}
