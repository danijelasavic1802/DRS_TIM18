"""REST API za korisnicki profil: pregled, izmena podataka, lozinka i profilna slika."""
from flask import Blueprint, jsonify, request
from flask_jwt_extended import current_user, jwt_required

from config import db
from model import User, UserSchema
from schemas.user import PasswordChangeSchema, ProfileUpdateSchema
from services import image_service

bp = Blueprint("users", __name__, url_prefix="/api/users")


@bp.route("/me", methods=["GET"])
@jwt_required()
def get_profile():
    return jsonify(UserSchema().dump(current_user)), 200


@bp.route("/me", methods=["PUT"])
@jwt_required()
def update_profile():
    data = ProfileUpdateSchema().load(request.get_json(silent=True) or {})

    if data["email"] != current_user.email and User.query.filter_by(email=data["email"]).first():
        return jsonify({
            "message": "Korisnik sa ovom email adresom već postoji.",
            "errors": {"email": ["Email adresa je zauzeta."]},
        }), 409

    for field, value in data.items():
        setattr(current_user, field, value)
    db.session.commit()
    return jsonify({"message": "Profil je uspešno izmenjen.", "user": UserSchema().dump(current_user)}), 200


@bp.route("/me/password", methods=["PUT"])
@jwt_required()
def change_password():
    data = PasswordChangeSchema().load(request.get_json(silent=True) or {})
    if not current_user.check_password(data["current_password"]):
        return jsonify({
            "message": "Trenutna lozinka nije ispravna.",
            "errors": {"current_password": ["Trenutna lozinka nije ispravna."]},
        }), 400

    current_user.set_password(data["new_password"])
    db.session.commit()
    return jsonify({"message": "Lozinka je uspešno promenjena."}), 200


@bp.route("/me/image", methods=["POST"])
@jwt_required()
def upload_profile_image():
    new_path = image_service.save_image(request.files.get("image"), "profiles")
    old_path = current_user.profile_image
    current_user.profile_image = new_path
    db.session.commit()
    image_service.delete_image(old_path)
    return jsonify({"message": "Profilna slika je sačuvana.", "user": UserSchema().dump(current_user)}), 200


@bp.route("/me/image", methods=["DELETE"])
@jwt_required()
def delete_profile_image():
    old_path = current_user.profile_image
    current_user.profile_image = None
    db.session.commit()
    image_service.delete_image(old_path)
    return jsonify({"message": "Profilna slika je uklonjena.", "user": UserSchema().dump(current_user)}), 200
