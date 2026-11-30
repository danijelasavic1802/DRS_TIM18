"""
WebSocket endpoint (flask-sock, kao na vezbi 6).

Klijent se povezuje na  ws://<engine>/ws?token=<JWT>
i preko ove konekcije prima real-time dogadjaje (services/realtime.py).
"""
from urllib.parse import urlparse

from flask import request
from flask_jwt_extended import decode_token
from flask_sock import Sock
from simple_websocket import ConnectionClosed

from config import db
from model import User
from services import auth_service, realtime
from settings import Settings

sock = Sock()

POLICY_VIOLATION = 1008


def _authenticate(token):
    """Vraca (user_id, role) za ispravan i neopozvan token, inace None."""
    if not token:
        return None
    try:
        claims = decode_token(token)
    except Exception:
        return None
    if auth_service.is_token_revoked(claims["jti"]):
        return None
    user = db.session.get(User, int(claims["sub"]))
    result = (user.id, user.role) if user else None
    # Konekcija traje dugo - ne drzimo vezu ka bazi otvorenom
    db.session.remove()
    return result


@sock.route("/ws")
def websocket(ws):
    # Dozvoljeni su klijenti sa adresa iz CLIENT_URL, kao i klijent koji se servira sa iste
    # adrese preko nginx proksija (Docker) - tada se Origin poklapa sa Host zaglavljem.
    origin = request.headers.get("Origin")
    same_host = origin and urlparse(origin).netloc == request.host
    if origin and origin.rstrip("/") not in Settings.CLIENT_URLS and not same_host:
        ws.close(reason=POLICY_VIOLATION, message="Nedozvoljen izvor.")
        return

    identity = _authenticate(request.args.get("token"))
    if identity is None:
        ws.close(reason=POLICY_VIOLATION, message="Potrebna je prijava.")
        return

    user_id, role = identity
    realtime.register(ws, user_id, role)
    try:
        realtime.send_to_socket(ws, "connected", {"user_id": user_id, "role": role})
        while True:
            message = ws.receive(timeout=60)
            if message == "ping":
                realtime.send_to_socket(ws, "pong", {})
    except ConnectionClosed:
        pass
    finally:
        realtime.unregister(ws)
