"""Administratorski izvestaji u PDF formatu."""
import os

from flask import Blueprint, jsonify, send_file
from flask_jwt_extended import current_user
from redis.exceptions import RedisError

from model.enums import Role
from services import report_service, stats_service
from utils.decorators import role_required

bp = Blueprint("reports", __name__, url_prefix="/api/admin/reports")


@bp.route("/overview", methods=["GET"])
@role_required(Role.ADMIN)
def overview():
    """Podaci koji ulaze u izvestaj (prikazuju se i u administratorskom panelu)."""
    top, from_cache = stats_service.top_authors_cached(5)
    by_mountain = stats_service.hikes_by_mountain()
    return jsonify({
        "counts": stats_service.platform_counts(),
        "top_authors": top,
        "top_from_cache": from_cache,
        "by_mountain": by_mountain,
        "most_visited": by_mountain[0] if by_mountain else None,
    }), 200


@bp.route("", methods=["GET"])
@role_required(Role.ADMIN)
def list_reports():
    return jsonify(report_service.recent_reports()), 200


@bp.route("", methods=["POST"])
@role_required(Role.ADMIN)
def create_report():
    try:
        job = report_service.start_report(current_user.id, "%s %s" % (current_user.first_name, current_user.last_name))
    except RedisError:
        return jsonify({"message": "Keš servis (Redis) trenutno nije dostupan."}), 503
    return jsonify({"message": "Izveštaj se generiše u zasebnom procesu. Dobićete obaveštenje kada bude spreman.",
                    "report": job}), 202


@bp.route("/<report_id>", methods=["GET"])
@role_required(Role.ADMIN)
def report_status(report_id):
    report = report_service.get_report(report_id)
    if report is None:
        return jsonify({"message": "Izveštaj nije pronađen ili je istekao."}), 404
    return jsonify(report), 200


@bp.route("/<report_id>/download", methods=["GET"])
@role_required(Role.ADMIN)
def download_report(report_id):
    report = report_service.get_report(report_id)
    path = report_service.report_path(report_id)
    if report is None or report.get("status") != "ZAVRSEN" or not os.path.isfile(path):
        return jsonify({"message": "Izveštaj nije spreman ili ne postoji."}), 404
    return send_file(path, mimetype="application/pdf", as_attachment=True,
                     download_name="izvestaj_%s.pdf" % report_id)
