"""
Podesavanja aplikacije.

Sve vrednosti se citaju iz environment promenljivih (fajl .env),
kako kljucevi i lozinke ne bi bili upisani u kod.
"""
import os
from datetime import timedelta

from dotenv import load_dotenv

load_dotenv()


def _int_env(name, default):
    return int(os.getenv(name, str(default)))


class Settings:
    """Konfiguracija koja se prosledjuje Flask aplikaciji."""

    # Baza podataka (MySQL preko SQLAlchemy ORM-a)
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        "mysql+mysqlconnector://drs_user:drs_pass@localhost:3307/drs_planinarenje?charset=utf8mb4",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True, "pool_recycle": 280}

    # Redis (kes baza)
    REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

    # JWT autentifikacija
    JWT_SECRET_KEY = os.getenv(
        "JWT_SECRET_KEY", "promeni-me-u-dugacak-tajni-kljuc-od-bar-32-karaktera"
    )
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=_int_env("JWT_EXPIRES_MINUTES", 60))

    # CORS - dozvoljene su samo adrese klijenta (vise adresa se odvaja zarezom)
    CLIENT_URL = os.getenv("CLIENT_URL", "http://localhost:5173")
    CLIENT_URLS = [u.strip().rstrip("/") for u in CLIENT_URL.split(",") if u.strip()]

    # Zastita od pogadjanja lozinke
    LOGIN_MAX_ATTEMPTS = _int_env("LOGIN_MAX_ATTEMPTS", 3)
    LOGIN_BLOCK_SECONDS = _int_env("LOGIN_BLOCK_SECONDS", 900)

    # Pocetni administrator
    ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@planinari.rs")
    ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "Admin1234")

    # Slanje imejla (u razvoju Mailpit iz docker-compose: http://localhost:8025)
    MAIL_HOST = os.getenv("MAIL_HOST", "localhost")
    MAIL_PORT = _int_env("MAIL_PORT", 1025)
    MAIL_USERNAME = os.getenv("MAIL_USERNAME", "")
    MAIL_PASSWORD = os.getenv("MAIL_PASSWORD", "")
    MAIL_USE_TLS = os.getenv("MAIL_USE_TLS", "0") == "1"
    MAIL_SENDER = os.getenv("MAIL_SENDER", "Planinarske staze <no-reply@planinari.rs>")

    # Otpremljene slike
    UPLOAD_FOLDER = os.path.abspath(
        os.getenv("UPLOAD_FOLDER", os.path.join(os.path.dirname(__file__), "uploads"))
    )
    MAX_IMAGE_MB = _int_env("MAX_IMAGE_MB", 5)
    MAX_CONTENT_LENGTH = (MAX_IMAGE_MB + 1) * 1024 * 1024

    # Kes (TTL u sekundama)
    POPULAR_TRAILS_TTL = _int_env("POPULAR_TRAILS_TTL", 600)
    POPULAR_TRAILS_LIMIT = _int_env("POPULAR_TRAILS_LIMIT", 6)
    TOP_AUTHORS_TTL = _int_env("TOP_AUTHORS_TTL", 600)
    TOP_AUTHORS_LIMIT = _int_env("TOP_AUTHORS_LIMIT", 5)

    # Vremenska prognoza (Open-Meteo, bez API kljuca)
    WEATHER_API_URL = os.getenv("WEATHER_API_URL", "https://api.open-meteo.com/v1/forecast")
    WEATHER_TIMEOUT_SECONDS = float(os.getenv("WEATHER_TIMEOUT_SECONDS", "5"))
    WEATHER_CACHE_TTL = _int_env("WEATHER_CACHE_TTL", 1800)          # 30 min
    WEATHER_BACKUP_TTL = _int_env("WEATHER_BACKUP_TTL", 21600)       # 6 h
    # Circuit breaker
    BREAKER_FAILURE_THRESHOLD = _int_env("BREAKER_FAILURE_THRESHOLD", 5)
    BREAKER_OPEN_SECONDS = _int_env("BREAKER_OPEN_SECONDS", 60)
    # Upozorenja o nevremenu (pragovi su isti za sve staze)
    STORM_CHECK_INTERVAL = _int_env("STORM_CHECK_INTERVAL", 1800)    # 30 min
    STORM_WIND_KMH = float(os.getenv("STORM_WIND_KMH", "60"))
    STORM_PRECIP_MM_24H = float(os.getenv("STORM_PRECIP_MM_24H", "30"))
    STORM_PRECIP_MM_HOUR = float(os.getenv("STORM_PRECIP_MM_HOUR", "8"))
    STORM_DEDUP_TTL = _int_env("STORM_DEDUP_TTL", 86400)             # isto upozorenje najvise jednom u 24 h
    START_WEATHER_WORKER = os.getenv("START_WEATHER_WORKER", "1") == "1"

    # Flask server
    FLASK_HOST = os.getenv("FLASK_HOST", "0.0.0.0")
    FLASK_PORT = _int_env("FLASK_PORT", 5000)
    FLASK_DEBUG = os.getenv("FLASK_DEBUG", "1") == "1"
