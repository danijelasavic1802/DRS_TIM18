"""Uslovi na vrhu staze + administratorski pregled kesa, circuit breaker-a i provere nevremena."""
import multiprocessing

from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from redis.exceptions import RedisError

from config import db, redis_client
from model import Trail, TrailFollow
from model.enums import Role
from services import circuit_breaker, weather_service
from settings import Settings
from utils.decorators import role_required

bp = Blueprint("weather", __name__, url_prefix="/api")


@bp.route("/trails/<int:trail_id>/weather", methods=["GET"])
@jwt_required()
def trail_weather(trail_id):
    """
    Zaseban poziv od ostatka stranice staze: ako API nije dostupan,
    stranica staze i dalje radi, a ovde se vraca rezervna kopija ili poruka.
    """
    trail = db.session.get(Trail, trail_id)
    if trail is None:
        return jsonify({"message": "Staza nije pronađena."}), 404

    forecast = weather_service.get_forecast(trail.peak_latitude, trail.peak_longitude, trail.highest_point_m)
    if forecast is None:
        return jsonify({"available": False,
                        "message": "Vremenska prognoza trenutno nije dostupna. Pokušajte kasnije."}), 200

    forecast.pop("next_24h", None)
    forecast["available"] = True
    if forecast["stale"]:
        forecast["message"] = "Vremenski servis trenutno nije dostupan – prikazani su poslednji sačuvani podaci koji možda nisu aktuelni."
    return jsonify(forecast), 200


# ---------------- administrator ----------------

@bp.route("/admin/weather/status", methods=["GET"])
@role_required(Role.ADMIN)
def weather_status():
    try:
        cache_keys = [k for k in redis_client.scan_iter("weather:*") if not k.startswith("weather:backup:")
                      and k != weather_service.SIMULATE_OUTAGE_KEY]
        backup_keys = list(redis_client.scan_iter("weather:backup:*"))
        storm_keys = list(redis_client.scan_iter("storm:sent:*"))
        simulate = bool(redis_client.exists(weather_service.SIMULATE_OUTAGE_KEY))
    except RedisError:
        cache_keys, backup_keys, storm_keys, simulate = [], [], [], False

    followed = db.session.query(TrailFollow.trail_id).distinct().count()
    return jsonify({
        "breaker": circuit_breaker.status(),
        "cache_entries": len(cache_keys),
        "backup_entries": len(backup_keys),
        "sent_alerts": len(storm_keys),
        "followed_trails": followed,
        "simulate_outage": simulate,
        "settings": {
            "cache_ttl": Settings.WEATHER_CACHE_TTL,
            "backup_ttl": Settings.WEATHER_BACKUP_TTL,
            "timeout": Settings.WEATHER_TIMEOUT_SECONDS,
            "check_interval": Settings.STORM_CHECK_INTERVAL,
            "wind_kmh": Settings.STORM_WIND_KMH,
            "precip_mm_24h": Settings.STORM_PRECIP_MM_24H,
            "precip_mm_hour": Settings.STORM_PRECIP_MM_HOUR,
        },
    }), 200


@bp.route("/admin/weather/check", methods=["POST"])
@role_required(Role.ADMIN)
def run_check_now():
    """Pokrece jednu proveru nevremena odmah, u zasebnom procesu (ne ceka se 30 min)."""
    from worker import run_single_check
    multiprocessing.active_children()
    multiprocessing.Process(target=run_single_check, name="storm-check", daemon=True).start()
    return jsonify({"message": "Provera nevremena je pokrenuta u zasebnom procesu. "
                               "Upozorenja stižu pratiocima za nekoliko sekundi."}), 202


@bp.route("/admin/weather/simulate-outage", methods=["POST"])
@role_required(Role.ADMIN)
def simulate_outage():
    """SAMO ZA TESTIRANJE: ukljucuje/iskljucuje simulaciju nedostupnosti vremenskog API-ja."""
    enabled = bool((request.get_json(silent=True) or {}).get("enabled"))
    try:
        if enabled:
            redis_client.set(weather_service.SIMULATE_OUTAGE_KEY, 1, ex=3600)
        else:
            redis_client.delete(weather_service.SIMULATE_OUTAGE_KEY)
    except RedisError:
        return jsonify({"message": "Redis nije dostupan."}), 503
    return jsonify({"simulate_outage": enabled,
                    "message": "Simulacija nedostupnosti API-ja je " + ("uključena." if enabled else "isključena.")}), 200


@bp.route("/admin/weather/clear-cache", methods=["POST"])
@role_required(Role.ADMIN)
def clear_weather_cache():
    """SAMO ZA TESTIRANJE: brise svezi kes prognoze (rezervna kopija ostaje), da bi se video poziv API-ja."""
    try:
        keys = [k for k in redis_client.scan_iter("weather:*") if not k.startswith("weather:backup:")
                and k != weather_service.SIMULATE_OUTAGE_KEY]
        if keys:
            redis_client.delete(*keys)
    except RedisError:
        return jsonify({"message": "Redis nije dostupan."}), 503
    return jsonify({"message": "Obrisano zapisa svežeg keša: %d (rezervne kopije su sačuvane)." % len(keys)}), 200
