"""
Dnevnik prelazaka i pracenje staza.

Kada neko zabelezi novi prelazak, svi koji prate stazu dobijaju
obavestenje u realnom vremenu (WebSocket) koje se cuva i u bazi.
"""
from flask import Blueprint, jsonify, request
from flask_jwt_extended import current_user, jwt_required
from marshmallow import fields

from config import db, ma
from model import HikeLog, Trail, TrailFollow, UserBasicSchema
from model.enums import Gender, NotificationType
from schemas.hike_log import HikeLogSchema
from services import image_service, notification_service

bp = Blueprint("hike_logs", __name__, url_prefix="/api")


class HikeLogOutSchema(ma.Schema):
    id = fields.Integer()
    trail_id = fields.Integer()
    hike_date = fields.Date()
    duration_min = fields.Integer()
    distance_km = fields.Float()
    weather = fields.String()
    image = fields.String(allow_none=True)
    created_at = fields.DateTime()
    user = fields.Nested(UserBasicSchema(only=("id", "first_name", "last_name", "profile_image")))
    trail_name = fields.Function(lambda log: log.trail.name)
    trail_mountain = fields.Function(lambda log: log.trail.mountain_range)


def fastest_log(trail_id):
    """Rekordni (najbrzi) prelazak staze; kod istog vremena prednost ima raniji zapis."""
    return (HikeLog.query.filter_by(trail_id=trail_id)
            .order_by(HikeLog.duration_min.asc(), HikeLog.hike_date.asc(), HikeLog.id.asc()).first())


def _form_data():
    return HikeLogSchema().load(request.form.to_dict())


def _own_log(log_id):
    log = db.session.get(HikeLog, log_id)
    if log is None:
        return None, (jsonify({"message": "Zapis nije pronađen."}), 404)
    if log.user_id != current_user.id:
        return None, (jsonify({"message": "Možete menjati samo svoje zapise."}), 403)
    return log, None


# ---------------- prelasci na stazi ----------------

@bp.route("/trails/<int:trail_id>/logs", methods=["GET"])
@jwt_required()
def trail_logs(trail_id):
    if db.session.get(Trail, trail_id) is None:
        return jsonify({"message": "Staza nije pronađena."}), 404
    logs = (HikeLog.query.filter_by(trail_id=trail_id)
            .order_by(HikeLog.hike_date.desc(), HikeLog.id.desc()).all())
    record = fastest_log(trail_id)
    schema = HikeLogOutSchema()
    return jsonify({
        "items": HikeLogOutSchema(many=True).dump(logs),
        "record": schema.dump(record) if record else None,
    }), 200


@bp.route("/trails/<int:trail_id>/logs", methods=["POST"])
@jwt_required()
def add_log(trail_id):
    trail = db.session.get(Trail, trail_id)
    if trail is None:
        return jsonify({"message": "Staza nije pronađena."}), 404

    data = _form_data()
    image_file = request.files.get("image")
    image_path = image_service.save_image(image_file, "logs") if image_file and image_file.filename else None

    previous_record = fastest_log(trail.id)
    log = HikeLog(trail_id=trail.id, user_id=current_user.id, image=image_path, **data)
    db.session.add(log)
    db.session.commit()

    is_record = previous_record is None or log.duration_min < previous_record.duration_min
    hours, minutes = divmod(log.duration_min, 60)

    # Obavestenje svima koji prate stazu (osim onome ko je zabelezio prelazak)
    follower_ids = [f.user_id for f in TrailFollow.query.filter_by(trail_id=trail.id).all()
                    if f.user_id != current_user.id]
    notification_service.notify(
        follower_ids, NotificationType.NOVI_PRELAZAK,
        "Novi prelazak: %s" % trail.name,
        "%s %s je %s stazu za %d h %02d min.%s" % (
            current_user.first_name, current_user.last_name,
            "prešla" if current_user.gender == Gender.ZENSKI else "prešao", hours, minutes,
            " Novi rekord staze!" if is_record else ""),
        trail_id=trail.id,
    )

    return jsonify({"message": "Prelazak je zabeležen." + (" Novi rekord staze!" if is_record else ""),
                    "log": HikeLogOutSchema().dump(log), "is_record": is_record}), 201


# ---------------- moj dnevnik ----------------

@bp.route("/logs/my", methods=["GET"])
@jwt_required()
def my_logs():
    logs = (HikeLog.query.filter_by(user_id=current_user.id)
            .order_by(HikeLog.hike_date.desc(), HikeLog.id.desc()).all())
    return jsonify(HikeLogOutSchema(many=True).dump(logs)), 200


@bp.route("/logs/<int:log_id>", methods=["PUT"])
@jwt_required()
def update_log(log_id):
    log, error = _own_log(log_id)
    if error:
        return error
    data = _form_data()

    old_image = None
    image_file = request.files.get("image")
    if image_file is not None and image_file.filename:
        old_image = log.image
        log.image = image_service.save_image(image_file, "logs")
    elif request.form.get("remove_image") == "true":
        old_image, log.image = log.image, None

    for field, value in data.items():
        setattr(log, field, value)
    db.session.commit()
    image_service.delete_image(old_image)
    return jsonify({"message": "Zapis je izmenjen.", "log": HikeLogOutSchema().dump(log)}), 200


@bp.route("/logs/<int:log_id>", methods=["DELETE"])
@jwt_required()
def delete_log(log_id):
    log, error = _own_log(log_id)
    if error:
        return error
    image_path = log.image
    db.session.delete(log)
    db.session.commit()
    image_service.delete_image(image_path)
    return jsonify({"message": "Zapis je obrisan."}), 200


# ---------------- pracenje staze ----------------

@bp.route("/trails/<int:trail_id>/follow", methods=["POST"])
@jwt_required()
def follow(trail_id):
    if db.session.get(Trail, trail_id) is None:
        return jsonify({"message": "Staza nije pronađena."}), 404
    if not TrailFollow.query.filter_by(trail_id=trail_id, user_id=current_user.id).first():
        db.session.add(TrailFollow(trail_id=trail_id, user_id=current_user.id))
        db.session.commit()
    count = TrailFollow.query.filter_by(trail_id=trail_id).count()
    return jsonify({"message": "Pratite stazu. Dobijaćete obaveštenja o novim prelascima.",
                    "is_following": True, "follower_count": count}), 200


@bp.route("/trails/<int:trail_id>/follow", methods=["DELETE"])
@jwt_required()
def unfollow(trail_id):
    follow_row = TrailFollow.query.filter_by(trail_id=trail_id, user_id=current_user.id).first()
    if follow_row:
        db.session.delete(follow_row)
        db.session.commit()
    count = TrailFollow.query.filter_by(trail_id=trail_id).count()
    return jsonify({"message": "Više ne pratite stazu.", "is_following": False, "follower_count": count}), 200
