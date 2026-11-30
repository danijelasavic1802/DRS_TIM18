"""
Real-time dogadjaji preko WebSocket-a.

Svaki Engine proces cuva listu svojih otvorenih WebSocket konekcija.
Dogadjaj se ne salje direktno, vec se objavljuje na Redis kanal (pub/sub),
a pozadinska nit u SVAKOM Engine procesu ga preuzima i prosledjuje svojim
konekcijama. Zahvaljujuci tome dogadjaj stize do korisnika bez obzira na to
na kom procesu/racunaru je povezan, a mogu ga poslati i zasebni procesi
(npr. worker za upozorenja o nevremenu u kasnijoj etapi).

Format poruke ka klijentu: {"type": "...", "data": {...}}
"""
import json
import threading
import time

from redis.exceptions import RedisError

from config import redis_client

CHANNEL = "drs:realtime"

_connections = {}          # ws -> {"user_id": int, "role": str, "lock": Lock}
_registry_lock = threading.Lock()
_listener_started = False


# ---------- objavljivanje ----------

def publish(event_type, data, user_ids=None, roles=None):
    """
    Objavljuje dogadjaj. Primaoci: korisnici iz user_ids i/ili sve uloge iz roles.
    Greska u Redis-u ne sme da obori HTTP zahtev, pa se samo zapisuje.
    """
    payload = {"type": event_type, "data": data, "user_ids": user_ids or [], "roles": roles or []}
    try:
        redis_client.publish(CHANNEL, json.dumps(payload, default=str))
    except RedisError as exc:
        print("[realtime] Dogadjaj nije objavljen (%s): %s" % (event_type, exc))


# ---------- registar konekcija ----------

def register(ws, user_id, role):
    with _registry_lock:
        _connections[ws] = {"user_id": user_id, "role": role, "lock": threading.Lock()}


def unregister(ws):
    with _registry_lock:
        _connections.pop(ws, None)


def send_to_socket(ws, event_type, data):
    info = _connections.get(ws)
    lock = info["lock"] if info else threading.Lock()
    with lock:
        ws.send(json.dumps({"type": event_type, "data": data}, default=str))


def _dispatch(payload):
    user_ids = set(payload.get("user_ids") or [])
    roles = set(payload.get("roles") or [])
    event_type = payload["type"]

    with _registry_lock:
        targets = [(ws, info) for ws, info in _connections.items()
                   if info["user_id"] in user_ids or info["role"] in roles]

    for ws, info in targets:
        # Kada se korisniku promeni uloga, azuriramo je i u registru
        if event_type == "role_changed" and info["user_id"] in user_ids:
            info["role"] = payload["data"].get("role", info["role"])
        try:
            with info["lock"]:
                ws.send(json.dumps({"type": event_type, "data": payload["data"]}, default=str))
        except Exception:
            unregister(ws)


# ---------- pozadinska nit koja slusa Redis ----------

def _listen_forever():
    while True:
        try:
            pubsub = redis_client.pubsub(ignore_subscribe_messages=True)
            pubsub.subscribe(CHANNEL)
            for message in pubsub.listen():
                try:
                    _dispatch(json.loads(message["data"]))
                except Exception as exc:
                    print("[realtime] Neispravan dogadjaj:", exc)
        except RedisError as exc:
            print("[realtime] Redis nije dostupan, ponovni pokusaj za 3s:", exc)
            time.sleep(3)


def start_listener():
    global _listener_started
    if _listener_started:
        return
    _listener_started = True
    threading.Thread(target=_listen_forever, name="realtime-listener", daemon=True).start()
