"""
Podesavanja gunicorn servera (koristi se samo u Docker-u / na Linux-u).

- vise worker PROCESA (workers) - svaki ima svoje WebSocket konekcije; dogadjaji
  stizu do svih preko Redis pub/sub-a, a stanje circuit breaker-a je u Redis-u,
  pa je zajednicko za sve procese
- gthread worker: svaka WebSocket konekcija koristi jednu nit (flask-sock)
"""
import os

bind = "0.0.0.0:%s" % os.getenv("FLASK_PORT", "5000")
workers = int(os.getenv("GUNICORN_WORKERS", "2"))
worker_class = "gthread"
threads = int(os.getenv("GUNICORN_THREADS", "50"))
timeout = 120
preload_app = True
accesslog = "-"
errorlog = "-"


def post_fork(server, worker):
    """Posle kreiranja worker procesa: nova konekcija ka bazi i nit za real-time dogadjaje."""
    from config import db
    from services import realtime
    from wsgi import app

    with app.app_context():
        db.engine.dispose()  # konekcije iz glavnog procesa se ne dele izmedju procesa
    realtime.start_listener()
    server.log.info("Worker %s spreman (real-time listener pokrenut)", worker.pid)
