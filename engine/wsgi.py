"""
Ulazna tacka za produkcijski server (gunicorn) u Docker-u:
    gunicorn -c gunicorn.conf.py wsgi:app

Aplikacija se pravi JEDNOM u glavnom gunicorn procesu (preload), pa se tabele
i administrator kreiraju samo jednom. Pozadinska nit za real-time dogadjaje se
pokrece u SVAKOM worker procesu posebno (gunicorn.conf.py -> post_fork).
"""
from app import create_app

app = create_app(start_background=False)
