"""
Engine - Flask aplikacija platforme za razmenu planinarskih staza.

Pokretanje (iz foldera engine):
    pipenv run python app.py
"""
import os
import time

from flask import Flask, jsonify
from flask_cors import CORS
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from config import db, jwt, ma
from routes.admin import bp as admin_bp
from routes.auth import bp as auth_bp
from routes.authors import bp as authors_bp
from routes.comments import bp as comments_bp
from routes.hike_logs import bp as hike_logs_bp
from routes.notifications import bp as notifications_bp
from routes.reports import bp as reports_bp
from routes.role_requests import bp as role_requests_bp
from routes.trails import bp as trails_bp
from routes.uploads import bp as uploads_bp
from routes.users import bp as users_bp
from routes.weather import bp as weather_bp
from routes.ws import sock
from services import realtime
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


def create_app(settings=Settings, start_background=True):
    app = Flask(__name__)
    app.config.from_object(settings)

    db.init_app(app)
    ma.init_app(app)
    jwt.init_app(app)
    CORS(app, resources={r"/api/*": {"origins": [settings.CLIENT_URL]}})

    register_jwt_callbacks(jwt)
    register_error_handlers(app)

    sock.init_app(app)
    for blueprint in (auth_bp, users_bp, role_requests_bp, admin_bp, uploads_bp, trails_bp, comments_bp,
                      hike_logs_bp, notifications_bp, authors_bp, weather_bp, reports_bp):
        app.register_blueprint(blueprint)
    os.makedirs(settings.UPLOAD_FOLDER, exist_ok=True)

    @app.route("/api/health")
    def health():
        return jsonify({"status": "ok"})

    with app.app_context():
        wait_for_database()
        db.create_all()
        ensure_admin()

    if start_background:
        # Nit koja prosledjuje real-time dogadjaje (Redis pub/sub -> WebSocket klijenti)
        realtime.start_listener()
    return app


if __name__ == "__main__":
    application = create_app()

    # Worker za proveru nevremena je ZASEBAN PROCES. U debug rezimu Flask pokrece aplikaciju dvaput
    # (nadzorni proces + proces koji radi), pa worker pokrecemo samo u procesu koji stvarno radi.
    if Settings.START_WEATHER_WORKER and (not Settings.FLASK_DEBUG or os.environ.get("WERKZEUG_RUN_MAIN") == "true"):
        from worker import start_worker_process
        start_worker_process()

    application.run(host=Settings.FLASK_HOST, port=Settings.FLASK_PORT, debug=Settings.FLASK_DEBUG)
