"""Statistika platforme: koristi je administratorski panel i PDF izvestaj."""
from sqlalchemy import func

from config import db
from model import HikeLog, RoleRequest, Trail, User
from model.enums import Role, RoleRequestStatus
from services import cache_service
from settings import Settings


def platform_counts():
    return {
        "users_total": User.query.count(),
        "planinari": User.query.filter_by(role=Role.PLANINAR).count(),
        "autori": User.query.filter_by(role=Role.AUTOR).count(),
        "admini": User.query.filter_by(role=Role.ADMIN).count(),
        "trails_total": Trail.query.count(),
        "hikes_total": HikeLog.query.count(),
        "pending_requests": RoleRequest.query.filter_by(status=RoleRequestStatus.NA_CEKANJU).count(),
    }


def hikes_by_mountain():
    """Broj zabelezenih prelazaka po planinskom masivu (najvise prvo)."""
    count_col = func.count(HikeLog.id)
    rows = (db.session.query(Trail.mountain_range, count_col)
            .join(HikeLog, HikeLog.trail_id == Trail.id)
            .group_by(Trail.mountain_range)
            .order_by(count_col.desc(), Trail.mountain_range.asc()).all())
    return [{"mountain_range": m, "hikes": int(c)} for m, c in rows]


def top_authors_cached(limit=5):
    """Top autori po prosecnoj oceni - koristi isti Redis kes kao pocetna stranica (cache:authors:top)."""
    cached = cache_service.get_json(cache_service.TOP_AUTHORS_KEY)
    if cached is not None and limit <= Settings.TOP_AUTHORS_LIMIT:
        return cached[:limit], True
    from routes.authors import top_authors
    items = top_authors(max(limit, Settings.TOP_AUTHORS_LIMIT))
    cache_service.set_json(cache_service.TOP_AUTHORS_KEY, items[:Settings.TOP_AUTHORS_LIMIT], Settings.TOP_AUTHORS_TTL)
    return items[:limit], False
