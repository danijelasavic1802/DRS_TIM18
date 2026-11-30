"""REST API za planinarske staze: pregled, objavljivanje, izmena, brisanje, ocene i omiljene."""
import math

from flask import Blueprint, jsonify, request
from flask_jwt_extended import current_user, jwt_required

from config import db
from model import Favorite, Rating, Trail
from model.enums import Role
from schemas.trail import RatingSchema, TrailSchema
from services import cache_service, image_service, trail_service, weather_service
from settings import Settings
from utils.decorators import role_required

bp = Blueprint("trails", __name__, url_prefix="/api/trails")


def _get_trail_or_404(trail_id):
    trail = db.session.get(Trail, trail_id)
    if trail is None:
        return None, (jsonify({"message": "Staza nije pronađena."}), 404)
    return trail, None


def _owned_trail(trail_id):
    """Stazu sme da menja/brise iskljucivo korisnik koji ju je objavio."""
    trail, error = _get_trail_or_404(trail_id)
    if error:
        return None, error
    if trail.author_id != current_user.id:
        return None, (jsonify({"message": "Stazu može da menja ili briše samo njen autor."}), 403)
    return trail, None


# ---------------- pregled ----------------

@bp.route("", methods=["GET"])
@jwt_required()
def list_trails():
    query, avg_col, count_col, fav_col = trail_service.trail_query()
    query = trail_service.apply_filters(query, request.args)
    sort = request.args.get("sort", "newest")
    query = trail_service.apply_sort(query, sort if sort in trail_service.SORTS else "newest",
                                     avg_col, count_col, fav_col)

    page = max(1, request.args.get("page", 1, type=int))
    per_page = min(48, max(1, request.args.get("per_page", 12, type=int)))
    total = query.count()
    rows = query.offset((page - 1) * per_page).limit(per_page).all()
    return jsonify({
        "items": trail_service.summaries(rows),
        "total": total,
        "page": page,
        "pages": max(1, math.ceil(total / per_page)),
    }), 200


@bp.route("/popular", methods=["GET"])
@jwt_required()
def popular_trails():
    """Najpopularnije staze (po prosecnoj oceni, pa po broju ocena i omiljenih) - KESIRANO u Redis-u."""
    cached = cache_service.get_json(cache_service.POPULAR_TRAILS_KEY)
    if cached is not None:
        response = jsonify({"items": cached, "from_cache": True})
        response.headers["X-Cache"] = "HIT"
        return response, 200

    query, avg_col, count_col, fav_col = trail_service.trail_query()
    rows = (query.order_by(avg_col.desc(), count_col.desc(), fav_col.desc(), Trail.id.desc())
            .limit(Settings.POPULAR_TRAILS_LIMIT).all())
    items = trail_service.summaries(rows)
    cache_service.set_json(cache_service.POPULAR_TRAILS_KEY, items, Settings.POPULAR_TRAILS_TTL)

    response = jsonify({"items": items, "from_cache": False})
    response.headers["X-Cache"] = "MISS"
    return response, 200


@bp.route("/mountains", methods=["GET"])
@jwt_required()
def mountain_ranges():
    rows = db.session.query(Trail.mountain_range).distinct().order_by(Trail.mountain_range).all()
    return jsonify([r[0] for r in rows]), 200


@bp.route("/mine", methods=["GET"])
@jwt_required()
def my_trails():
    query, _, _, _ = trail_service.trail_query()
    rows = query.filter(Trail.author_id == current_user.id).order_by(Trail.created_at.desc()).all()
    return jsonify(trail_service.summaries(rows)), 200


@bp.route("/favorites", methods=["GET"])
@jwt_required()
def favorite_trails():
    query, _, _, _ = trail_service.trail_query()
    rows = (query.join(Favorite, (Favorite.trail_id == Trail.id) & (Favorite.user_id == current_user.id))
            .order_by(Favorite.created_at.desc()).all())
    return jsonify(trail_service.summaries(rows)), 200


@bp.route("/<int:trail_id>", methods=["GET"])
@jwt_required()
def get_trail(trail_id):
    data = trail_service.detail(trail_id, current_user)
    if data is None:
        return jsonify({"message": "Staza nije pronađena."}), 404
    return jsonify(data), 200


# ---------------- objavljivanje, izmena, brisanje ----------------

@bp.route("", methods=["POST"])
@role_required(Role.AUTOR)
def create_trail():
    data = TrailSchema().load(request.form.to_dict())
    image_file = request.files.get("image")
    if image_file is None or not image_file.filename:
        return jsonify({"message": "Podaci nisu ispravni.", "errors": {"image": ["Slika staze je obavezna."]}}), 400
    image_path = image_service.save_image(image_file, "trails")

    trail = Trail(author_id=current_user.id, image=image_path)
    trail_service.apply_data(trail, data)
    db.session.add(trail)
    db.session.commit()

    cache_service.invalidate_trail_lists()
    return jsonify({"message": "Staza je uspešno objavljena.", "trail": trail_service.detail(trail.id, current_user)}), 201


@bp.route("/<int:trail_id>", methods=["PUT"])
@jwt_required()
def update_trail(trail_id):
    trail, error = _owned_trail(trail_id)
    if error:
        return error
    data = TrailSchema().load(request.form.to_dict())
    old_coords = weather_service.coord_key(trail.peak_latitude, trail.peak_longitude)
    old_lat, old_lon = trail.peak_latitude, trail.peak_longitude

    old_image = None
    image_file = request.files.get("image")
    if image_file is not None and image_file.filename:
        old_image = trail.image
        trail.image = image_service.save_image(image_file, "trails")

    trail_service.apply_data(trail, data)
    db.session.commit()
    image_service.delete_image(old_image)

    # Izuzetak od isticanja po TTL-u: promenjene koordinate vrha -> stari kes prognoze vise ne vazi
    if weather_service.coord_key(trail.peak_latitude, trail.peak_longitude) != old_coords:
        weather_service.invalidate_coordinates(old_lat, old_lon)

    cache_service.invalidate_trail_lists()
    return jsonify({"message": "Staza je izmenjena.", "trail": trail_service.detail(trail.id, current_user)}), 200


@bp.route("/<int:trail_id>", methods=["DELETE"])
@jwt_required()
def delete_trail(trail_id):
    trail, error = _owned_trail(trail_id)
    if error:
        return error

    images = [trail.image] + [c.image for c in trail.comments] + [h.image for h in trail.hike_logs]
    db.session.delete(trail)
    db.session.commit()
    for path in images:
        image_service.delete_image(path)

    cache_service.invalidate_trail_lists()
    return jsonify({"message": "Staza je obrisana."}), 200


# ---------------- ocene i omiljene ----------------

@bp.route("/<int:trail_id>/rating", methods=["PUT"])
@jwt_required()
def rate_trail(trail_id):
    trail, error = _get_trail_or_404(trail_id)
    if error:
        return error
    if trail.author_id == current_user.id:
        return jsonify({"message": "Ne možete oceniti sopstvenu stazu."}), 403

    value = RatingSchema().load(request.get_json(silent=True) or {})["value"]
    rating = Rating.query.filter_by(trail_id=trail.id, user_id=current_user.id).first()
    if rating is None:
        db.session.add(Rating(trail_id=trail.id, user_id=current_user.id, value=value))
    else:
        rating.value = value
    db.session.commit()

    cache_service.invalidate_trail_lists()  # nova ocena menja listu najpopularnijih
    return jsonify({"message": "Ocena je sačuvana.", "trail": trail_service.detail(trail.id, current_user)}), 200


@bp.route("/<int:trail_id>/favorite", methods=["POST"])
@jwt_required()
def add_favorite(trail_id):
    trail, error = _get_trail_or_404(trail_id)
    if error:
        return error
    if not Favorite.query.filter_by(trail_id=trail.id, user_id=current_user.id).first():
        db.session.add(Favorite(trail_id=trail.id, user_id=current_user.id))
        db.session.commit()
        cache_service.invalidate_trail_lists()
    return jsonify({"message": "Staza je dodata u omiljene.", "trail": trail_service.detail(trail.id, current_user)}), 200


@bp.route("/<int:trail_id>/favorite", methods=["DELETE"])
@jwt_required()
def remove_favorite(trail_id):
    trail, error = _get_trail_or_404(trail_id)
    if error:
        return error
    favorite = Favorite.query.filter_by(trail_id=trail.id, user_id=current_user.id).first()
    if favorite:
        db.session.delete(favorite)
        db.session.commit()
        cache_service.invalidate_trail_lists()
    return jsonify({"message": "Staza je uklonjena iz omiljenih.", "trail": trail_service.detail(trail.id, current_user)}), 200
