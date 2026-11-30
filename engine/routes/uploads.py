"""Javni pristup otpremljenim slikama: GET /api/uploads/<putanja>."""
from flask import Blueprint, send_from_directory

from settings import Settings

bp = Blueprint("uploads", __name__, url_prefix="/api/uploads")


@bp.route("/<path:filename>", methods=["GET"])
def get_upload(filename):
    # send_from_directory sprecava pristup fajlovima van foldera uploads
    return send_from_directory(Settings.UPLOAD_FOLDER, filename, max_age=3600)
