"""Javni profil autora i top lista autora (kesirana u Redis-u)."""
from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required
from sqlalchemy import func

from config import db
from model import HikeLog, Rating, Trail, User
from services import cache_service, trail_service
from settings import Settings

bp = Blueprint("authors", __name__, url_prefix="/api/authors")


def top_authors(limit):
    """Autori sortirani po prosecnoj oceni svih njihovih staza (pa po broju ocena)."""
    avg_col = func.avg(Rating.value)
    count_col = func.count(Rating.id)
    rows = (db.session.query(User, avg_col.label("avg_rating"), count_col.label("rating_count"))
            .join(Trail, Trail.author_id == User.id)
            .join(Rating, Rating.trail_id == Trail.id)
            .group_by(User.id)
            .order_by(avg_col.desc(), count_col.desc(), User.id.asc())
            .limit(limit).all())
    result = []
    for user, avg_rating, rating_count in rows:
        result.append({
            "id": user.id,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "profile_image": user.profile_image,
            "avg_rating": round(float(avg_rating), 2),
            "rating_count": int(rating_count),
            "trail_count": Trail.query.filter_by(author_id=user.id).count(),
        })
    return result


@bp.route("/top", methods=["GET"])
@jwt_required()
def get_top_authors():
    """Top lista autora - KESIRANO u Redis-u (kljuc cache:authors:top)."""
    cached = cache_service.get_json(cache_service.TOP_AUTHORS_KEY)
    if cached is not None:
        response = jsonify({"items": cached, "from_cache": True})
        response.headers["X-Cache"] = "HIT"
        return response, 200

    items = top_authors(Settings.TOP_AUTHORS_LIMIT)
    cache_service.set_json(cache_service.TOP_AUTHORS_KEY, items, Settings.TOP_AUTHORS_TTL)
    response = jsonify({"items": items, "from_cache": False})
    response.headers["X-Cache"] = "MISS"
    return response, 200


@bp.route("/<int:user_id>", methods=["GET"])
@jwt_required()
def author_profile(user_id):
    user = db.session.get(User, user_id)
    if user is None:
        return jsonify({"message": "Korisnik nije pronađen."}), 404

    avg_rating, rating_count = (db.session.query(func.avg(Rating.value), func.count(Rating.id))
                                .join(Trail, Trail.id == Rating.trail_id)
                                .filter(Trail.author_id == user.id).one())

    # Najvisi osvojeni vrh = najveca nadmorska visina medju stazama koje je zabelezio u dnevniku
    highest = (db.session.query(Trail.id, Trail.name, Trail.highest_point_m, Trail.mountain_range)
               .join(HikeLog, HikeLog.trail_id == Trail.id)
               .filter(HikeLog.user_id == user.id)
               .order_by(Trail.highest_point_m.desc()).first())

    query, _, _, _ = trail_service.trail_query()
    rows = query.filter(Trail.author_id == user.id).order_by(Trail.created_at.desc()).all()

    return jsonify({
        "id": user.id,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "profile_image": user.profile_image,
        "role": user.role,
        "country": user.country,
        "joined_at": user.created_at.isoformat(),
        "trail_count": len(rows),
        "avg_rating": round(float(avg_rating), 2) if avg_rating is not None else None,
        "rating_count": int(rating_count),
        "hike_count": HikeLog.query.filter_by(user_id=user.id).count(),
        "highest_peak": {
            "trail_id": highest[0], "trail_name": highest[1],
            "height_m": highest[2], "mountain_range": highest[3],
        } if highest else None,
        "trails": trail_service.summaries(rows),
    }), 200
