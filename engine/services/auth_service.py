"""
Bezbednosni podaci u Redis-u:

  login:fail:<email>   - broj uzastopnih neuspesnih prijava (TTL = trajanje blokade)
  login:block:<email>  - postoji dok je korisnik blokiran (TTL npr. 15 min)
  jwt:blocklist:<jti>  - token odjavljenog korisnika, cuva se do isteka tokena
"""
import time

from config import redis_client
from settings import Settings

FAIL_KEY = "login:fail:{}"
BLOCK_KEY = "login:block:{}"
BLOCKLIST_KEY = "jwt:blocklist:{}"


def blocked_seconds_left(email):
    """Koliko je jos sekundi korisnik blokiran (0 ako nije blokiran)."""
    ttl = redis_client.ttl(BLOCK_KEY.format(email))
    return ttl if ttl and ttl > 0 else 0


def register_failed_attempt(email):
    """
    Belezi neuspesnu prijavu.
    Vraca (preostali_pokusaji, sekunde_blokade). Na treci neuspeh korisnik se blokira.
    """
    fail_key = FAIL_KEY.format(email)
    attempts = redis_client.incr(fail_key)
    if attempts == 1:
        redis_client.expire(fail_key, Settings.LOGIN_BLOCK_SECONDS)

    if attempts >= Settings.LOGIN_MAX_ATTEMPTS:
        redis_client.setex(BLOCK_KEY.format(email), Settings.LOGIN_BLOCK_SECONDS, 1)
        redis_client.delete(fail_key)
        return 0, Settings.LOGIN_BLOCK_SECONDS

    return Settings.LOGIN_MAX_ATTEMPTS - attempts, 0


def reset_failed_attempts(email):
    redis_client.delete(FAIL_KEY.format(email))


def revoke_token(jti, expires_at):
    """Stavlja token na crnu listu do trenutka njegovog isteka."""
    ttl = int(expires_at - time.time())
    if ttl > 0:
        redis_client.setex(BLOCKLIST_KEY.format(jti), ttl, 1)


def is_token_revoked(jti):
    return redis_client.exists(BLOCKLIST_KEY.format(jti)) == 1
