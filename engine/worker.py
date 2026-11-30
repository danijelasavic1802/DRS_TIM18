"""
WORKER - zaseban proces koji periodicno (STORM_CHECK_INTERVAL, npr. svakih 30 min)
proverava prognozu za staze koje neko prati i salje upozorenja o nevremenu.

Pokrece se na dva nacina:
  1) automatski iz Engine-a (START_WEATHER_WORKER=1) kao multiprocessing.Process
  2) samostalno, u posebnom terminalu ili Docker kontejneru:   python worker.py
Upozorenja stizu do korisnika preko Redis pub/sub -> Engine -> WebSocket.
"""
import multiprocessing
import time


def _sleep_while_parent_alive(seconds):
    parent = multiprocessing.parent_process()
    end = time.time() + seconds
    while time.time() < end:
        if parent is not None and not parent.is_alive():
            return False
        time.sleep(1)
    return True


def run_cycle(app):
    from services.storm_service import check_storms
    with app.app_context():
        try:
            report = check_storms()
            print("[worker pid=%s] Provera nevremena: %s" % (multiprocessing.current_process().pid, report))
            return report
        except Exception as exc:  # worker ne sme da padne zbog jednog neuspelog ciklusa
            print("[worker] Greska u ciklusu provere:", exc)
            return None
        finally:
            from config import db
            db.session.remove()


def run_worker():
    from app import create_app
    from settings import Settings

    app = create_app(start_background=False)
    print("[worker pid=%s] Pokrenut. Provera na svakih %d s." % (
        multiprocessing.current_process().pid, Settings.STORM_CHECK_INTERVAL))
    time.sleep(5)  # sacekaj da se Engine podigne
    while True:
        run_cycle(app)
        if not _sleep_while_parent_alive(Settings.STORM_CHECK_INTERVAL):
            print("[worker] Engine je ugasen - gasim i worker.")
            return


def run_single_check():
    """Jedna provera odmah (administrator: 'Pokreni proveru sada') - takodje u zasebnom procesu."""
    from app import create_app
    run_cycle(create_app(start_background=False))


def start_worker_process():
    process = multiprocessing.Process(target=run_worker, name="storm-worker", daemon=True)
    process.start()
    return process


if __name__ == "__main__":
    run_worker()
