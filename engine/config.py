"""
Zajednicki objekti aplikacije (po uzoru na config.py sa vezbi).

db    - SQLAlchemy (ORM za MySQL)
ma    - Marshmallow (serijalizacija/validacija)
jwt   - JWT autentifikacija
redis_client - konekcija ka Redis kes bazi
"""
import redis
from flask_jwt_extended import JWTManager
from flask_marshmallow import Marshmallow
from flask_sqlalchemy import SQLAlchemy

from settings import Settings

db = SQLAlchemy()
ma = Marshmallow()
jwt = JWTManager()

# Konekcija se stvarno otvara tek pri prvoj komandi ka Redis-u.
redis_client = redis.Redis.from_url(Settings.REDIS_URL, decode_responses=True)
