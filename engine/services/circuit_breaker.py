"""
Circuit breaker za poziv vremenskog API-ja. Stanje se cuva u REDIS-u,
pa je zajednicko za sve Engine procese i za worker proces.

Kljucevi:
  cb:weather:failures    - broj UZASTOPNIH gresaka/timeout-a
  cb:weather:open        - postoji dok je breaker OTVOREN (TTL = BREAKER_OPEN_SECONDS, npr. 60 s)
  cb:weather:probe       - "brava" koja dozvoljava samo JEDAN probni poziv u poluotvorenom stanju

Stanja:
  ZATVOREN     - pozivi idu ka API-ju, greske se broje
  OTVOREN      - posle praga gresaka (npr. 5) pozivi se obustavljaju dok kljuc cb:weather:open ne istekne
  POLUOTVOREN  - kljuc je istekao, a broj gresaka je i dalje >= praga: propusta se jedan probni poziv;
                 uspeh -> ZATVOREN, neuspeh -> ponovo OTVOREN
"""
from redis.exceptions import RedisError

from config import redis_client
from settings import Settings

FAILURES_KEY = "cb:weather:failures"
OPEN_KEY = "cb:weather:open"
PROBE_KEY = "cb:weather:probe"

CLOSED = "ZATVOREN"
OPEN = "OTVOREN"
HALF_OPEN = "POLUOTVOREN"


def _failures():
    return int(redis_client.get(FAILURES_KEY) or 0)


def state():
    try:
        if redis_client.exists(OPEN_KEY):
            return OPEN
        if _failures() >= Settings.BREAKER_FAILURE_THRESHOLD:
            return HALF_OPEN
        return CLOSED
    except RedisError:
        return CLOSED


def allow_request():
    """
    Da li sme da se pozove API.
    U poluotvorenom stanju samo prvi zahtev dobija dozvolu (probni poziv), ostali odmah dobijaju rezervnu kopiju.
    """
    current = state()
    if current == CLOSED:
        return True
    if current == OPEN:
        return False
    try:
        lock_seconds = int(Settings.WEATHER_TIMEOUT_SECONDS) + 5
        return bool(redis_client.set(PROBE_KEY, 1, nx=True, ex=lock_seconds))
    except RedisError:
        return True


def record_success():
    try:
        redis_client.delete(FAILURES_KEY, OPEN_KEY, PROBE_KEY)
    except RedisError:
        pass


def record_failure():
    try:
        was_half_open = state() == HALF_OPEN
        failures = redis_client.incr(FAILURES_KEY)
        if was_half_open or failures >= Settings.BREAKER_FAILURE_THRESHOLD:
            redis_client.setex(OPEN_KEY, Settings.BREAKER_OPEN_SECONDS, 1)
            print("[breaker] OTVOREN na %d s (uzastopnih gresaka: %d)" % (Settings.BREAKER_OPEN_SECONDS, failures))
        redis_client.delete(PROBE_KEY)
    except RedisError:
        pass


def status():
    """Podaci za administratorski panel."""
    try:
        open_ttl = redis_client.ttl(OPEN_KEY)
        return {
            "state": state(),
            "failures": _failures(),
            "threshold": Settings.BREAKER_FAILURE_THRESHOLD,
            "open_seconds": Settings.BREAKER_OPEN_SECONDS,
            "open_ttl": open_ttl if open_ttl and open_ttl > 0 else 0,
        }
    except RedisError:
        return {"state": "NEPOZNATO", "failures": 0, "threshold": Settings.BREAKER_FAILURE_THRESHOLD,
                "open_seconds": Settings.BREAKER_OPEN_SECONDS, "open_ttl": 0}
