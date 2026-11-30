"""Lista obavestenja prijavljenog korisnika (zvonce u meniju)."""
from flask import Blueprint, jsonify
from flask_jwt_extended import current_user, jwt_required

from config import db
from model import Notification
from services.notification_service import NotificationSchema

bp = Blueprint("notifications", __name__, url_prefix="/api/notifications")


@bp.route("", methods=["GET"])
@jwt_required()
def list_notifications():
    items = (Notification.query.filter_by(user_id=current_user.id)
             .order_by(Notification.created_at.desc(), Notification.id.desc()).limit(50).all())
    unread = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
    return jsonify({"items": NotificationSchema(many=True).dump(items), "unread_count": unread}), 200


@bp.route("/read-all", methods=["POST"])
@jwt_required()
def read_all():
    Notification.query.filter_by(user_id=current_user.id, is_read=False).update({"is_read": True})
    db.session.commit()
    return jsonify({"message": "Sva obaveštenja su označena kao pročitana.", "unread_count": 0}), 200


@bp.route("/<int:notification_id>/read", methods=["POST"])
@jwt_required()
def read_one(notification_id):
    notification = Notification.query.filter_by(id=notification_id, user_id=current_user.id).first()
    if notification is None:
        return jsonify({"message": "Obaveštenje nije pronađeno."}), 404
    notification.is_read = True
    db.session.commit()
    unread = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
    return jsonify({"message": "Označeno kao pročitano.", "unread_count": unread}), 200
