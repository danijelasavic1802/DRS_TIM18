"""
Engine - Flask aplikacija platforme za razmenu planinarskih staza.

Pokretanje (iz foldera engine):
    pipenv run python app.py
"""
import time

from flask import Flask, jsonify
from flask_cors import CORS
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from config import db, jwt, ma
from routes.auth import bp as auth_bp
from services.seed_service import ensure_admin
from settings import Settings
from utils.handlers import register_error_handlers, register_jwt_callbacks
import model  # noqa: F401  (registruje sve modele pre create_all)


def wait_for_database(retries=15, delay=2):
    """MySQL kontejneru treba nekoliko sekundi da se podigne, pa pokusavamo vise puta."""
    for attempt in range(1, retries + 1):
        try:
            db.session.execute(text("SELECT 1"))
            return
        except OperationalError:
            db.session.rollback()
            print("[db] Baza jos nije spremna (pokusaj %d/%d)..." % (attempt, retries))
            time.sleep(delay)
    raise RuntimeError("Nije moguce povezati se sa bazom podataka.")


def create_app(settings=Settings):
    app = Flask(__name__)
    app.config.from_object(settings)

    db.init_app(app)
    ma.init_app(app)
    jwt.init_app(app)
    CORS(app, resources={r"/api/*": {"origins": [settings.CLIENT_URL]}})

    register_jwt_callbacks(jwt)
    register_error_handlers(app)

    app.register_blueprint(auth_bp)

    @app.route("/api/health")
    def health():
        return jsonify({"status": "ok"})

    with app.app_context():
        wait_for_database()
        db.create_all()
        ensure_admin()

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(host=Settings.FLASK_HOST, port=Settings.FLASK_PORT, debug=Settings.FLASK_DEBUG)
