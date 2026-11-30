"""
Provera nevremena za najvise tacke staza koje imaju bar jednog pratioca.

Pragovi (iz konfiguracije, isti za sve staze):
  - grmljavina: WMO kod vremena 95, 96 ili 99
  - jak vetar: brzina vetra ili udari > STORM_WIND_KMH (npr. 60 km/h)
  - obilne padavine: > STORM_PRECIP_MM_HOUR u jednom satu ili > STORM_PRECIP_MM_24H ukupno za 24 h

Isto upozorenje (ista staza + isti dogadjaj + isti dan) salje se samo jednom:
kljuc  storm:sent:<staza>:<dogadjaj>:<datum>  sa TTL-om STORM_DEDUP_TTL u Redis-u.
Provera koristi ISTI kes i ISTI circuit breaker kao prikaz prognoze.
"""
from datetime import datetime

from redis.exceptions import RedisError

from config import db, redis_client
from model import Trail, TrailFollow
from model.enums import NotificationType
from services import circuit_breaker, notification_service, weather_service
from settings import Settings

THUNDERSTORM_CODES = {95, 96, 99}

EVENT_LABELS = {
    "GRMLJAVINA": "grmljavina",
    "JAK_VETAR": "jak vetar",
    "OBILNE_PADAVINE": "obilne padavine",
}


def _fmt(time_text):
    moment = datetime.fromisoformat(time_text)
    return "%02d.%02d. u %02d h" % (moment.day, moment.month, moment.hour)


def detect_events(next_24h):
    """Vraca listu najavljenih dogadjaja: [{type, first_time, detail}]."""
    events = []

    storm_hours = [h for h in next_24h if h.get("weather_code") in THUNDERSTORM_CODES]
    if storm_hours:
        events.append({"type": "GRMLJAVINA", "first_time": storm_hours[0]["time"], "detail": None})

    windy = [h for h in next_24h
             if max(h.get("wind_speed") or 0, h.get("wind_gusts") or 0) > Settings.STORM_WIND_KMH]
    if windy:
        peak = max(max(h.get("wind_speed") or 0, h.get("wind_gusts") or 0) for h in windy)
        events.append({"type": "JAK_VETAR", "first_time": windy[0]["time"],
                       "detail": "vetar do %d km/h" % round(peak)})

    total = sum(h.get("precipitation") or 0 for h in next_24h)
    heavy_hours = [h for h in next_24h if (h.get("precipitation") or 0) > Settings.STORM_PRECIP_MM_HOUR]
    if heavy_hours or total > Settings.STORM_PRECIP_MM_24H:
        first = heavy_hours[0]["time"] if heavy_hours else next((h["time"] for h in next_24h if h.get("precipitation")), next_24h[0]["time"])
        events.append({"type": "OBILNE_PADAVINE", "first_time": first,
                       "detail": "padavine do %.0f mm za 24 h" % total})
    return events


def _mark_sent_once(trail_id, event):
    """True samo prvi put za istu stazu i isti dogadjaj (SET NX sa TTL-om)."""
    day = event["first_time"][:10]
    key = "storm:sent:%d:%s:%s" % (trail_id, event["type"], day)
    try:
        return bool(redis_client.set(key, 1, nx=True, ex=Settings.STORM_DEDUP_TTL))
    except RedisError:
        return False


def check_storms():
    """Jedan ciklus provere. Vraca kratak izvestaj (za log i administratora)."""
    report = {"checked_trails": 0, "alerts_sent": 0, "skipped": False, "reason": None}

    if circuit_breaker.state() == circuit_breaker.OPEN:
        report.update(skipped=True, reason="circuit breaker je otvoren")
        return report

    trails = (db.session.query(Trail).join(TrailFollow, TrailFollow.trail_id == Trail.id)
              .distinct().all())
    for trail in trails:
        forecast = weather_service.get_forecast(trail.peak_latitude, trail.peak_longitude, trail.highest_point_m)
        if forecast is None or forecast.get("stale"):
            # API nije dostupan -> ovaj ciklus se preskace (ne saljemo upozorenja na osnovu starih podataka)
            report.update(skipped=True, reason="vremenski API nije dostupan")
            break
        report["checked_trails"] += 1

        follower_ids = [f.user_id for f in TrailFollow.query.filter_by(trail_id=trail.id).all()]
        for event in detect_events(forecast.get("next_24h", [])):
            if not _mark_sent_once(trail.id, event):
                continue
            label = EVENT_LABELS[event["type"]]
            notification_service.notify(
                follower_ids, NotificationType.NEVREME,
                "Upozorenje o nevremenu: %s" % trail.name,
                "Na vrhu staze „%s“ (%d m) u narednih 24 h najavljeno je nevreme – %s%s, od %s." % (
                    trail.name, trail.highest_point_m, label,
                    " (%s)" % event["detail"] if event["detail"] else "", _fmt(event["first_time"])),
                trail_id=trail.id,
            )
            report["alerts_sent"] += 1
    return report
