"""Upiti i serijalizacija staza (prosecna ocena, broj ocena, broj omiljenih)."""
from sqlalchemy import func, or_

from config import db
from model import Comment, Favorite, HikeLog, Rating, Trail, TrailFollow, TrailStep, UserBasicSchema

SORTS = {"newest", "rating", "favorites"}


def _aggregates():
    rating_sq = (db.session.query(Rating.trail_id.label("trail_id"),
                                  func.avg(Rating.value).label("avg_rating"),
                                  func.count(Rating.id).label("rating_count"))
                 .group_by(Rating.trail_id).subquery())
    favorite_sq = (db.session.query(Favorite.trail_id.label("trail_id"),
                                    func.count(Favorite.id).label("favorite_count"))
                   .group_by(Favorite.trail_id).subquery())
    return rating_sq, favorite_sq


def trail_query():
    """Upit koji uz svaku stazu vraca i prosecnu ocenu, broj ocena i broj omiljenih."""
    rating_sq, favorite_sq = _aggregates()
    avg_col = func.coalesce(rating_sq.c.avg_rating, 0)
    count_col = func.coalesce(rating_sq.c.rating_count, 0)
    fav_col = func.coalesce(favorite_sq.c.favorite_count, 0)
    query = (db.session.query(Trail, avg_col.label("avg_rating"), count_col.label("rating_count"),
                              fav_col.label("favorite_count"))
             .outerjoin(rating_sq, rating_sq.c.trail_id == Trail.id)
             .outerjoin(favorite_sq, favorite_sq.c.trail_id == Trail.id))
    return query, avg_col, count_col, fav_col


def apply_filters(query, args):
    search = (args.get("search") or "").strip()
    if search:
        like = "%%%s%%" % search
        query = query.filter(or_(Trail.name.ilike(like), Trail.mountain_range.ilike(like)))
    for param, column in (("mountain", Trail.mountain_range), ("difficulty", Trail.difficulty),
                          ("type", Trail.trail_type), ("season", Trail.season)):
        value = (args.get(param) or "").strip()
        if value:
            query = query.filter(column == value)
    return query


def apply_sort(query, sort, avg_col, count_col, fav_col):
    if sort == "rating":
        return query.order_by(avg_col.desc(), count_col.desc(), Trail.id.desc())
    if sort == "favorites":
        return query.order_by(fav_col.desc(), avg_col.desc(), Trail.id.desc())
    return query.order_by(Trail.created_at.desc(), Trail.id.desc())


def _num(value):
    return float(value) if value is not None else None


def _iso(value):
    """Datum u ISO formatu (isti kao u ostalim odgovorima API-ja)."""
    return value.isoformat() if value is not None else None


def summary(trail, avg_rating, rating_count, favorite_count):
    """Kratak prikaz staze za liste."""
    return {
        "id": trail.id,
        "name": trail.name,
        "mountain_range": trail.mountain_range,
        "trail_type": trail.trail_type,
        "difficulty": trail.difficulty,
        "length_km": _num(trail.length_km),
        "elevation_gain_m": trail.elevation_gain_m,
        "highest_point_m": trail.highest_point_m,
        "estimated_duration_min": trail.estimated_duration_min,
        "season": trail.season,
        "image": trail.image,
        "is_marked": trail.is_marked,
        "has_water_source": trail.has_water_source,
        "has_mountain_hut": trail.has_mountain_hut,
        "kid_friendly": trail.kid_friendly,
        "pets_allowed": trail.pets_allowed,
        "created_at": _iso(trail.created_at),
        "author": UserBasicSchema(only=("id", "first_name", "last_name", "profile_image")).dump(trail.author),
        "avg_rating": round(float(avg_rating or 0), 2),
        "rating_count": int(rating_count or 0),
        "favorite_count": int(favorite_count or 0),
    }


def summaries(rows):
    return [summary(*row) for row in rows]


def detail(trail_id, user):
    """Svi podaci o stazi + podaci vezani za trenutnog korisnika."""
    query, _, _, _ = trail_query()
    row = query.filter(Trail.id == trail_id).first()
    if row is None:
        return None
    trail = row[0]
    data = summary(*row)
    my_rating = Rating.query.filter_by(trail_id=trail.id, user_id=user.id).first()
    data.update({
        "author_id": trail.author_id,
        "peak_latitude": _num(trail.peak_latitude),
        "peak_longitude": _num(trail.peak_longitude),
        "start_time_of_day": trail.start_time_of_day,
        "recommended_group_size": trail.recommended_group_size,
        "equipment": trail.equipment,
        "steps": [step.description for step in trail.steps],
        "updated_at": _iso(trail.updated_at),
        "comment_count": Comment.query.filter_by(trail_id=trail.id).count(),
        "is_owner": trail.author_id == user.id,
        "my_rating": my_rating.value if my_rating else None,
        "is_favorite": Favorite.query.filter_by(trail_id=trail.id, user_id=user.id).first() is not None,
        "is_following": TrailFollow.query.filter_by(trail_id=trail.id, user_id=user.id).first() is not None,
        "follower_count": TrailFollow.query.filter_by(trail_id=trail.id).count(),
        "log_count": HikeLog.query.filter_by(trail_id=trail.id).count(),
    })
    return data


def apply_data(trail, data):
    """Upisuje validirane podatke iz forme u stazu (ukljucujuci deonice)."""
    steps = data.pop("steps")
    for field, value in data.items():
        setattr(trail, field, value)
    trail.steps = [TrailStep(step_order=i + 1, description=text) for i, text in enumerate(steps)]
