import { useEffect, useState } from 'react';
import { weatherApi } from '../api/trailApi';
import { formatDateTime } from '../utils/format';
import { dayName, formatVisibility, weatherInfo } from '../utils/weather';

const SOURCE_LABELS = {
  api: { text: 'sveže sa Open-Meteo API-ja', cls: 'api' },
  cache: { text: 'iz Redis keša', cls: 'cache' },
  backup: { text: 'rezervna kopija', cls: 'backup' },
};

/**
 * Uslovi na najvisoj tacki staze. Ucitava se ZASEBNO od ostatka stranice,
 * pa nedostupnost vremenskog servisa ne utice na prikaz staze.
 */
export default function WeatherCard({ trailId, peakHeight }) {
  const [data, setData] = useState(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    setData(null);
    setFailed(false);
    weatherApi.forTrail(trailId).then(setData).catch(() => setFailed(true));
  }, [trailId]);

  return (
    <section className="card side-card weather">
      <h3 className="weather__title">⛰️ Uslovi na vrhu <span className="muted small">({peakHeight} m)</span></h3>

      {!data && !failed && <p className="muted small">Učitavanje prognoze...</p>}
      {(failed || (data && !data.available)) && (
        <div className="alert alert--warning small">
          {data?.message || 'Vremenska prognoza trenutno nije dostupna. Pokušajte kasnije.'}
        </div>
      )}

      {data?.available && (() => {
        const now = data.current;
        const info = weatherInfo(now.weather_code);
        const source = SOURCE_LABELS[data.source];
        return (
          <>
            {data.stale && <div className="alert alert--warning small">⚠️ {data.message}</div>}
            <div className="weather__now">
              <span className="weather__icon">{info.icon}</span>
              <div>
                <div className="weather__temp">{Math.round(now.temperature)}°C</div>
                <div className="muted small">{info.label}</div>
              </div>
            </div>
            <dl className="weather__facts">
              <div><dt>💨 Vetar</dt><dd>{Math.round(now.wind_speed)} km/h{now.wind_gusts != null && <span className="muted small"> (udari {Math.round(now.wind_gusts)})</span>}</dd></div>
              <div><dt>🌧️ Padavine</dt><dd>{now.precipitation} mm</dd></div>
              <div><dt>👁️ Vidljivost</dt><dd>{formatVisibility(now.visibility_m)}</dd></div>
            </dl>

            <h4 className="weather__subtitle">Naredna 3 dana</h4>
            <ul className="weather__days">
              {data.daily.map((d) => {
                const di = weatherInfo(d.weather_code);
                return (
                  <li key={d.date}>
                    <span className="weather__day">{dayName(d.date)}</span>
                    <span title={di.label}>{di.icon}</span>
                    <span><strong>{Math.round(d.temp_max)}°</strong> / {Math.round(d.temp_min)}°</span>
                    <span className="muted small">{d.precipitation_sum} mm · {Math.round(d.wind_speed_max)} km/h</span>
                  </li>
                );
              })}
            </ul>

            <div className={`weather__source weather__source--${source.cls}`}>
              Izvor: {source.text} · ažurirano {formatDateTime(data.fetched_at)}
            </div>
          </>
        );
      })()}
    </section>
  );
}
