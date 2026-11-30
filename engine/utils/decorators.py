"""Dekoratori za zastitu ruta po ulogama."""
from functools import wraps

from flask import jsonify
from flask_jwt_extended import current_user, verify_jwt_in_request


def role_required(*roles):
    """
    Dozvoljava pristup samo korisnicima sa nekom od navedenih uloga.
    Uloga se cita iz baze (ne iz tokena), pa promena uloge vazi odmah.
    """
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            if current_user.role not in roles:
                return jsonify({"message": "Nemate dozvolu za ovu akciju."}), 403
            return fn(*args, **kwargs)
        return wrapper
    return decorator
