"""REST API za autentifikaciju: registracija, prijava (JWT), odjava i trenutni korisnik."""
from flask import Blueprint, jsonify, request
from flask_jwt_extended import create_access_token, current_user, get_jwt, jwt_required

from config import db
from model import User, UserBasicSchema, UserSchema
from model.enums import Role
from schemas.auth import LoginSchema, RegisterSchema
from services import auth_service, realtime

bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def _minutes_text(seconds):
    minutes = max(1, (seconds + 59) // 60)
    return "%d min" % minutes


@bp.route("/register", methods=["POST"])
def register():
    data = RegisterSchema().load(request.get_json(silent=True) or {})

    if User.query.filter_by(email=data["email"]).first():
        return jsonify({
            "message": "Korisnik sa ovom email adresom već postoji.",
            "errors": {"email": ["Email adresa je zauzeta."]},
        }), 409

    password = data.pop("password")
    user = User(**data)
    user.role = Role.PLANINAR  # svaki novi korisnik je planinar (citalac)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    # Administratori vide novog korisnika u listi bez osvezavanja stranice
    realtime.publish("user_registered", UserBasicSchema().dump(user), roles=[Role.ADMIN])
    return jsonify({
        "message": "Registracija je uspešna. Sada se možete prijaviti.",
        "user": UserSchema().dump(user),
    }), 201


@bp.route("/login", methods=["POST"])
def login():
    data = LoginSchema().load(request.get_json(silent=True) or {})
    email = data["email"]

    blocked = auth_service.blocked_seconds_left(email)
    if blocked:
        return jsonify({
            "message": "Pristup je privremeno blokiran zbog previše neuspešnih pokušaja. "
                       "Pokušajte ponovo za %s." % _minutes_text(blocked),
            "retry_after": blocked,
        }), 429

    user = User.query.filter_by(email=email).first()
    if user is None or not user.check_password(data["password"]):
        attempts_left, block_seconds = auth_service.register_failed_attempt(email)
        if block_seconds:
            return jsonify({
                "message": "Tri neuspešna pokušaja. Pristup je blokiran na %s." % _minutes_text(block_seconds),
                "retry_after": block_seconds,
            }), 429
        return jsonify({
            "message": "Pogrešan email ili lozinka. Preostalo pokušaja: %d." % attempts_left,
            "attempts_left": attempts_left,
        }), 401

    auth_service.reset_failed_attempts(email)
    access_token = create_access_token(identity=str(user.id), additional_claims={"role": user.role})
    return jsonify({"access_token": access_token, "user": UserSchema().dump(user)}), 200


@bp.route("/logout", methods=["POST"])
@jwt_required()
def logout():
    claims = get_jwt()
    auth_service.revoke_token(claims["jti"], claims["exp"])
    return jsonify({"message": "Uspešno ste se odjavili."}), 200


@bp.route("/me", methods=["GET"])
@jwt_required()
def me():
    return jsonify(UserSchema().dump(current_user)), 200
