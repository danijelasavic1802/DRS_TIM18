"""Administratorske funkcije: korisnici i zahtevi za promenu uloge."""
from flask import Blueprint, jsonify, request
from flask_jwt_extended import current_user

from config import db
from model import RoleRequest, RoleRequestSchema, User, UserBasicSchema
from model.enums import NotificationType, Role, RoleRequestStatus, utc_now
from schemas.role_request import RejectRequestSchema
from services import cache_service, email_templates, image_service, notification_service, realtime
from services.email_service import send_email_async
from utils.decorators import role_required

bp = Blueprint("admin", __name__, url_prefix="/api/admin")


# ---------------- korisnici ----------------

@bp.route("/users", methods=["GET"])
@role_required(Role.ADMIN)
def list_users():
    users = User.query.order_by(User.created_at.desc(), User.id.desc()).all()
    return jsonify(UserBasicSchema(many=True).dump(users)), 200


@bp.route("/users/<int:user_id>", methods=["DELETE"])
@role_required(Role.ADMIN)
def delete_user(user_id):
    user = db.session.get(User, user_id)
    if user is None:
        return jsonify({"message": "Korisnik nije pronađen."}), 404
    if user.role == Role.ADMIN:
        return jsonify({"message": "Nalog administratora nije moguće obrisati."}), 400

    # Brisu se i sve slike korisnika (profilna, staze, komentari, prelasci)
    images = [user.profile_image] + [t.image for t in user.trails] + [c.image for c in user.comments] \
        + [h.image for h in user.hike_logs]
    for trail in user.trails:
        images += [c.image for c in trail.comments] + [h.image for h in trail.hike_logs]
    db.session.delete(user)
    db.session.commit()
    for path in images:
        image_service.delete_image(path)
    cache_service.invalidate_trail_lists()

    # Ako je korisnik trenutno prijavljen, odmah ga odjavljujemo
    realtime.publish("account_deleted", {"message": "Vaš nalog je obrisao administrator."}, user_ids=[user_id])
    realtime.publish("user_deleted", {"id": user_id}, roles=[Role.ADMIN])
    return jsonify({"message": "Korisnik je obrisan."}), 200


# ---------------- zahtevi za ulogu autora ----------------

@bp.route("/role-requests", methods=["GET"])
@role_required(Role.ADMIN)
def list_role_requests():
    query = RoleRequest.query
    status = request.args.get("status")
    if status in RoleRequestStatus.ALL:
        query = query.filter_by(status=status)
    requests = query.order_by(RoleRequest.created_at.desc(), RoleRequest.id.desc()).all()
    return jsonify(RoleRequestSchema(many=True).dump(requests)), 200


def _get_pending_request(request_id):
    role_request = db.session.get(RoleRequest, request_id)
    if role_request is None:
        return None, (jsonify({"message": "Zahtev nije pronađen."}), 404)
    if role_request.status != RoleRequestStatus.NA_CEKANJU:
        return None, (jsonify({"message": "O ovom zahtevu je već odlučeno."}), 409)
    return role_request, None


def _notify_decision(role_request, title, message, email):
    user = role_request.user
    db.session.commit()
    # Obavestenje u listi obavestenja (zvonce) + real-time
    notification_service.notify([user.id], NotificationType.ZAHTEV_ZA_ULOGU, title, message)

    data = RoleRequestSchema().dump(role_request)
    # Mejl se salje u zasebnom procesu - HTTP odgovor ne ceka slanje
    subject, text, html = email
    send_email_async(user.email, subject, text, html)
    # Korisnik odmah dobija novu ulogu u aplikaciji, a ostali administratori osvezen spisak
    realtime.publish("role_changed", {"role": user.role, "status": role_request.status,
                                      "title": title, "message": message}, user_ids=[user.id])
    realtime.publish("role_request_decided", data, roles=[Role.ADMIN])
    return data


@bp.route("/role-requests/<int:request_id>/approve", methods=["POST"])
@role_required(Role.ADMIN)
def approve_request(request_id):
    role_request, error = _get_pending_request(request_id)
    if error:
        return error

    role_request.status = RoleRequestStatus.ODOBREN
    role_request.decided_at = utc_now()
    role_request.user.role = Role.AUTOR

    data = _notify_decision(
        role_request,
        "Zahtev za ulogu autora je odobren",
        "Čestitamo! Sada imate ulogu autora i možete da objavljujete staze.",
        email_templates.role_request_approved(role_request.user.first_name),
    )
    return jsonify({"message": "Zahtev je odobren. Korisniku je poslat mejl.", "request": data}), 200


@bp.route("/role-requests/<int:request_id>/reject", methods=["POST"])
@role_required(Role.ADMIN)
def reject_request(request_id):
    payload = RejectRequestSchema().load(request.get_json(silent=True) or {})
    role_request, error = _get_pending_request(request_id)
    if error:
        return error

    role_request.status = RoleRequestStatus.ODBIJEN
    role_request.decided_at = utc_now()
    role_request.rejection_reason = payload["reason"]

    data = _notify_decision(
        role_request,
        "Zahtev za ulogu autora je odbijen",
        "Razlog: %s" % payload["reason"],
        email_templates.role_request_rejected(role_request.user.first_name, payload["reason"]),
    )
    return jsonify({"message": "Zahtev je odbijen. Korisniku je poslat mejl.", "request": data}), 200


@bp.route("/stats", methods=["GET"])
@role_required(Role.ADMIN)
def stats():
    """Osnovni brojevi za administratorski panel (prosiruje se u etapi 6)."""
    return jsonify({
        "users_total": User.query.count(),
        "planinari": User.query.filter_by(role=Role.PLANINAR).count(),
        "autori": User.query.filter_by(role=Role.AUTOR).count(),
        "pending_requests": RoleRequest.query.filter_by(status=RoleRequestStatus.NA_CEKANJU).count(),
    }), 200
