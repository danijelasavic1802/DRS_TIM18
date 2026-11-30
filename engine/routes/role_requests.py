"""Zahtev planinara za dodelu uloge autora."""
from flask import Blueprint, jsonify
from flask_jwt_extended import current_user, jwt_required

from config import db
from model import RoleRequest, RoleRequestSchema
from model.enums import Role, RoleRequestStatus
from services import realtime

bp = Blueprint("role_requests", __name__, url_prefix="/api/role-requests")


@bp.route("", methods=["POST"])
@jwt_required()
def create_request():
    if current_user.role != Role.PLANINAR:
        return jsonify({"message": "Samo korisnik sa ulogom planinara može da traži ulogu autora."}), 400

    pending = RoleRequest.query.filter_by(user_id=current_user.id, status=RoleRequestStatus.NA_CEKANJU).first()
    if pending:
        return jsonify({"message": "Već imate zahtev koji čeka odluku administratora."}), 409

    role_request = RoleRequest(user_id=current_user.id)
    db.session.add(role_request)
    db.session.commit()

    data = RoleRequestSchema().dump(role_request)
    # Administratori vide novi zahtev u realnom vremenu (WebSocket)
    realtime.publish("role_request_created", data, roles=[Role.ADMIN])
    return jsonify({"message": "Zahtev je poslat administratoru.", "request": data}), 201


@bp.route("/my", methods=["GET"])
@jwt_required()
def my_requests():
    requests = (RoleRequest.query.filter_by(user_id=current_user.id)
                .order_by(RoleRequest.created_at.desc(), RoleRequest.id.desc()).all())
    return jsonify(RoleRequestSchema(many=True).dump(requests)), 200
