"""Jedinstveni JSON odgovori za greske i JWT dogadjaje."""
from flask import jsonify
from marshmallow import ValidationError
from redis.exceptions import RedisError
from sqlalchemy.exc import OperationalError
from werkzeug.exceptions import HTTPException

from config import db
from model import User
from services import auth_service


def register_jwt_callbacks(jwt):
    @jwt.user_lookup_loader
    def load_user(_jwt_header, jwt_data):
        return db.session.get(User, int(jwt_data["sub"]))

    @jwt.token_in_blocklist_loader
    def token_revoked(_jwt_header, jwt_data):
        return auth_service.is_token_revoked(jwt_data["jti"])

    @jwt.user_lookup_error_loader
    def user_not_found(_jwt_header, _jwt_data):
        return jsonify({"message": "Korisnik više ne postoji."}), 401

    @jwt.expired_token_loader
    def token_expired(_jwt_header, _jwt_data):
        return jsonify({"message": "Sesija je istekla. Prijavite se ponovo."}), 401

    @jwt.revoked_token_loader
    def token_was_revoked(_jwt_header, _jwt_data):
        return jsonify({"message": "Odjavljeni ste. Prijavite se ponovo."}), 401

    @jwt.invalid_token_loader
    def token_invalid(_reason):
        return jsonify({"message": "Neispravan token."}), 401

    @jwt.unauthorized_loader
    def token_missing(_reason):
        return jsonify({"message": "Potrebna je prijava."}), 401


def register_error_handlers(app):
    @app.errorhandler(ValidationError)
    def validation_error(err):
        return jsonify({"message": "Podaci nisu ispravni.", "errors": err.messages}), 400

    @app.errorhandler(RedisError)
    def redis_error(_err):
        return jsonify({"message": "Keš servis (Redis) trenutno nije dostupan."}), 503

    @app.errorhandler(OperationalError)
    def database_error(_err):
        db.session.rollback()
        return jsonify({"message": "Baza podataka trenutno nije dostupna."}), 503

    @app.errorhandler(HTTPException)
    def http_error(err):
        messages = {404: "Resurs nije pronađen.", 405: "Metoda nije dozvoljena.",
                    413: "Fajl je prevelik."}
        return jsonify({"message": messages.get(err.code, err.description)}), err.code

    @app.errorhandler(Exception)
    def unexpected_error(err):
        app.logger.exception(err)
        db.session.rollback()
        return jsonify({"message": "Došlo je do greške na serveru."}), 500
