"""
Vremenski uslovi na najvisoj tacki staze (Open-Meteo). API poziva ISKLJUCIVO Engine.

Kes u Redis-u (kljuc = koordinate zaokruzene na 2 decimale, pa staze sa istim vrhom dele zapis):
  weather:<lat>:<lon>          - sveza prognoza, TTL WEATHER_CACHE_TTL (30 min); ne invalidira se rucno,
                                 vec istice (izuzetak: izmena koordinata vrha staze)
  weather:backup:<lat>:<lon>   - rezervna kopija, TTL WEATHER_BACKUP_TTL (6 h); koristi se kada API nije dostupan
  weather:simulate_outage      - (samo za testiranje) dok postoji, svaki poziv API-ja se ponasa kao timeout

Poziv API-ja ima timeout i zasticen je circuit breaker-om (services/circuit_breaker.py).
"""
import json
from datetime import datetime, timedelta, timezone

import requests
from redis.exceptions import RedisError

from config import redis_client
from services import circuit_breaker
from settings import Settings

SIMULATE_OUTAGE_KEY = "weather:simulate_outage"


class WeatherApiError(Exception):
    pass


def coord_key(lat, lon):
    return "%.2f:%.2f" % (round(float(lat), 2), round(float(lon), 2))


def cache_key(lat, lon):
    return "weather:" + coord_key(lat, lon)


def backup_key(lat, lon):
    return "weather:backup:" + coord_key(lat, lon)


# ---------------- poziv API-ja ----------------

def _fetch_from_api(lat, lon, elevation=None):
    try:
        if redis_client.exists(SIMULATE_OUTAGE_KEY):
            raise WeatherApiError("Simulirana nedostupnost API-ja (timeout)")
    except RedisError:
        pass

    params = {
        "latitude": round(float(lat), 4),
        "longitude": round(float(lon), 4),
        "current": "temperature_2m,precipitation,weather_code,wind_speed_10m,wind_gusts_10m,visibility",
        "hourly": "temperature_2m,precipitation,weather_code,wind_speed_10m,wind_gusts_10m,visibility",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,"
                 "wind_speed_10m_max,wind_gusts_10m_max",
        "timezone": "auto",
        "forecast_days": 4,
        "wind_speed_unit": "kmh",
    }
    if elevation:
        params["elevation"] = int(elevation)  # prognoza za visinu vrha, a ne za podnozje

    try:
        response = requests.get(Settings.WEATHER_API_URL, params=params, timeout=Settings.WEATHER_TIMEOUT_SECONDS)
    except requests.Timeout:
        raise WeatherApiError("Isteklo je vreme čekanja na vremenski API (timeout)")
    except requests.RequestException as exc:
        raise WeatherApiError("Vremenski API nije dostupan: %s" % exc.__class__.__name__)
    if response.status_code != 200:
        raise WeatherApiError("Vremenski API je vratio status %d" % response.status_code)
    try:
        return _normalize(response.json())
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise WeatherApiError("Neispravan odgovor vremenskog API-ja: %s" % exc)


def _normalize(raw):
    """Pretvara odgovor Open-Meteo API-ja u nas format."""
    current = raw["current"]
    hourly = raw.get("hourly", {})
    daily = raw["daily"]
    times = hourly.get("time", [])

    # Satni podaci za narednih 24 h (koristi ih provera nevremena)
    now_local = datetime.fromisoformat(current["time"]).replace(minute=0)
    end_local = now_local + timedelta(hours=24)
    next_24h = []
    for i, t in enumerate(times):
        moment = datetime.fromisoformat(t)
        if now_local <= moment < end_local:
            next_24h.append({
                "time": t,
                "weather_code": hourly.get("weather_code", [None] * len(times))[i],
                "wind_speed": hourly.get("wind_speed_10m", [None] * len(times))[i],
                "wind_gusts": hourly.get("wind_gusts_10m", [None] * len(times))[i],
                "precipitation": hourly.get("precipitation", [None] * len(times))[i],
            })

    visibility = current.get("visibility")
    if visibility is None and "visibility" in hourly:
        # rezerva: vidljivost iz satnih podataka za tekuci sat
        for i, t in enumerate(times):
            if datetime.fromisoformat(t) >= now_local:
                visibility = hourly["visibility"][i]
                break

    days = []
    for i, day in enumerate(daily["time"][1:4], start=1):   # naredna tri dana
        days.append({
            "date": day,
            "weather_code": daily["weather_code"][i],
            "temp_max": daily["temperature_2m_max"][i],
            "temp_min": daily["temperature_2m_min"][i],
            "precipitation_sum": daily["precipitation_sum"][i],
            "wind_speed_max": daily["wind_speed_10m_max"][i],
            "wind_gusts_max": daily.get("wind_gusts_10m_max", [None] * len(daily["time"]))[i],
        })

    return {
        "current": {
            "time": current["time"],
            "temperature": current.get("temperature_2m"),
            "wind_speed": current.get("wind_speed_10m"),
            "wind_gusts": current.get("wind_gusts_10m"),
            "precipitation": current.get("precipitation"),
            "visibility_m": visibility,
            "weather_code": current.get("weather_code"),
        },
        "daily": days,
        "next_24h": next_24h,
        "elevation": raw.get("elevation"),
        "fetched_at": datetime.now(timezone.utc).isoformat(),
    }


# ---------------- javna funkcija ----------------

def _read(key):
    try:
        raw = redis_client.get(key)
        return json.loads(raw) if raw else None
    except (RedisError, ValueError):
        return None


def get_forecast(lat, lon, elevation=None):
    """
    Vraca prognozu sa oznakom izvora:
      source = "cache"  - sveza kopija iz Redis-a
      source = "api"    - upravo preuzeto sa API-ja (i upisano u kes i rezervnu kopiju)
      source = "backup" - API nije dostupan / breaker je otvoren -> rezervna kopija, stale = True
    ili None ako nema ni API-ja ni rezervne kopije.
    """
    cached = _read(cache_key(lat, lon))
    if cached:
        return dict(cached, source="cache", stale=False)

    error = None
    if circuit_breaker.allow_request():
        try:
            data = _fetch_from_api(lat, lon, elevation)
            payload = json.dumps(data)
            try:
                redis_client.setex(cache_key(lat, lon), Settings.WEATHER_CACHE_TTL, payload)
                redis_client.setex(backup_key(lat, lon), Settings.WEATHER_BACKUP_TTL, payload)
            except RedisError:
                pass
            circuit_breaker.record_success()
            return dict(data, source="api", stale=False)
        except WeatherApiError as exc:
            error = str(exc)
            print("[weather]", error)
            circuit_breaker.record_failure()
    else:
        error = "Circuit breaker je otvoren – pozivi ka API-ju su privremeno obustavljeni."

    backup = _read(backup_key(lat, lon))
    if backup:
        return dict(backup, source="backup", stale=True, error=error)
    return None


def invalidate_coordinates(lat, lon):
    """Jedini rucni izuzetak: kada autor promeni koordinate vrha, stari kes vise ne vazi."""
    try:
        redis_client.delete(cache_key(lat, lon))
    except RedisError:
        pass
