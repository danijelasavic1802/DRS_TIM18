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

    # CORS - dozvoljen je samo URL klijenta
    CLIENT_URL = os.getenv("CLIENT_URL", "http://localhost:5173")

    # Zastita od pogadjanja lozinke
    LOGIN_MAX_ATTEMPTS = _int_env("LOGIN_MAX_ATTEMPTS", 3)
    LOGIN_BLOCK_SECONDS = _int_env("LOGIN_BLOCK_SECONDS", 900)

    # Pocetni administrator
    ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@planinari.rs")
    ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "Admin1234")

    # Flask server
    FLASK_HOST = os.getenv("FLASK_HOST", "0.0.0.0")
    FLASK_PORT = _int_env("FLASK_PORT", 5000)
    FLASK_DEBUG = os.getenv("FLASK_DEBUG", "1") == "1"
