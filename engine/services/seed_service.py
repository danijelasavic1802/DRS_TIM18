"""Pocetni podaci: administrator se kreira automatski ako ne postoji."""
from datetime import date

from config import db
from model import User
from model.enums import Gender, Role
from settings import Settings


def ensure_admin():
    email = Settings.ADMIN_EMAIL.strip().lower()
    if User.query.filter_by(email=email).first():
        return

    admin = User(
        first_name="Glavni",
        last_name="Administrator",
        email=email,
        birth_date=date(1990, 1, 1),
        gender=Gender.MUSKI,
        country="Srbija",
        street="Trg Dositeja Obradovića",
        street_number="6",
        role=Role.ADMIN,
    )
    admin.set_password(Settings.ADMIN_PASSWORD)
    db.session.add(admin)
    db.session.commit()
    print("[seed] Kreiran administrator:", email)
