"""
Kes u Redis-u.

Kljucevi i strategija:
  cache:trails:popular   - lista najpopularnijih staza (TTL POPULAR_TRAILS_TTL, podrazumevano 10 min)

Invalidacija: kljuc se BRISE cim se promene podaci od kojih lista zavisi
(nova/izmenjena/obrisana staza, nova ocena, promena omiljenih, brisanje korisnika).
Sledeci zahtev tada cita iz baze i ponovo puni kes. TTL je dodatna zastita
da podaci u kesu nikad ne budu stariji od zadatog vremena.
Ako Redis nije dostupan, aplikacija radi dalje i cita direktno iz baze.
"""
import json

from redis.exceptions import RedisError

from config import redis_client

POPULAR_TRAILS_KEY = "cache:trails:popular"


def get_json(key):
    try:
        raw = redis_client.get(key)
    except RedisError:
        return None
    return json.loads(raw) if raw else None


def set_json(key, value, ttl_seconds):
    try:
        redis_client.setex(key, ttl_seconds, json.dumps(value, default=str))
    except RedisError:
        pass


def delete(*keys):
    try:
        redis_client.delete(*keys)
    except RedisError:
        pass


def invalidate_trail_lists():
    """Poziva se posle svake promene koja utice na popularnost staza."""
    delete(POPULAR_TRAILS_KEY)
