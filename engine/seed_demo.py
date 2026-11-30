"""
Test podaci za odbranu projekta.

Pokretanje:
    lokalno:   py -3.9 -m pipenv run python seed_demo.py
    Docker:    docker compose exec engine python seed_demo.py

Pravi 7 korisnika (svi imaju lozinku Planina1), 8 staza na pravim vrhovima Srbije
sa slikama, ocene, omiljene, pracenja, komentare i prelaske. Pokrece se samo jednom:
ako demo korisnici vec postoje, skripta ne radi nista.
"""
import os
import random
from datetime import date, timedelta

from PIL import Image, ImageDraw

from app import create_app
from config import db
from model import Comment, Favorite, HikeLog, Rating, RoleRequest, Trail, TrailFollow, TrailStep, User
from model.enums import Gender, Role
from services import cache_service
from settings import Settings

PASSWORD = "Planina1"

USERS = [
    # ime, prezime, email, pol, uloga
    ("Milan", "Petrović", "milan@demo.rs", Gender.MUSKI, Role.AUTOR),
    ("Jelena", "Marković", "jelena@demo.rs", Gender.ZENSKI, Role.AUTOR),
    ("Stefan", "Nikolić", "stefan@demo.rs", Gender.MUSKI, Role.AUTOR),
    ("Marija", "Jovanović", "marija@demo.rs", Gender.ZENSKI, Role.PLANINAR),
    ("Nikola", "Đorđević", "nikola@demo.rs", Gender.MUSKI, Role.PLANINAR),
    ("Ivana", "Stojanović", "ivana@demo.rs", Gender.ZENSKI, Role.PLANINAR),
    ("Luka", "Ilić", "luka@demo.rs", Gender.MUSKI, Role.PLANINAR),
]

TRAILS = [
    dict(author="milan@demo.rs", name="Stara planina – uspon na Midžor sa Babinog zuba", mountain_range="Stara planina",
         trail_type="USPON_NA_VRH", length_km=12.5, elevation_gain_m=850, highest_point_m=2169,
         peak_latitude=43.394722, peak_longitude=22.6775, season="LETO", start_time_of_day="RANO_JUTRO",
         estimated_duration_min=330, difficulty="ZAHTEVNA", recommended_group_size="2-8",
         equipment="Planinarske cipele, štapovi, najmanje 2 l vode, vetrovka, kapa i krema za sunčanje",
         steps=["Babin zub – Ravni sinjac, oko 3 km makadamom, blag uspon",
                "Ravni sinjac – Kopren, šumskim putem pa preko livada",
                "Kopren – Midžor, strmiji uspon grebenom do vrha (2169 m)"],
         tags=dict(is_marked=True, has_water_source=True, pets_allowed=True), colors=((126, 171, 210), (52, 96, 70))),
    dict(author="jelena@demo.rs", name="Kopaonik – Pančićev vrh iz Brzeća", mountain_range="Kopaonik",
         trail_type="KRUZNA", length_km=16.0, elevation_gain_m=900, highest_point_m=2017,
         peak_latitude=43.274, peak_longitude=20.824, season="CELA_GODINA", start_time_of_day="JUTRO",
         estimated_duration_min=360, difficulty="SREDNJA", recommended_group_size="2-10",
         equipment="Planinarske cipele, topla odeća, voda i hrana za ceo dan",
         steps=["Brzeće – Duboka, šumskom stazom uz potok", "Duboka – Suvo Rudište, preko skijaških staza",
                "Suvo Rudište – Pančićev vrh, kratak uspon do mauzoleja", "Povratak preko Krčmara do Brzeća"],
         tags=dict(is_marked=True, has_mountain_hut=True, kid_friendly=True), colors=((168, 196, 224), (60, 110, 80))),
    dict(author="jelena@demo.rs", name="Tara – vidikovac Banjska stena", mountain_range="Tara",
         trail_type="JEDNOSMERNA", length_km=6.0, elevation_gain_m=150, highest_point_m=1065,
         peak_latitude=43.9597, peak_longitude=19.4031, season="CELA_GODINA", start_time_of_day="POPODNE",
         estimated_duration_min=120, difficulty="LAKA", recommended_group_size="1-15",
         equipment="Udobna obuća, foto-aparat",
         steps=["Mitrovac – šumski put kroz četinarsku šumu", "Banjska stena – vidikovac nad kanjonom Drine"],
         tags=dict(is_marked=True, kid_friendly=True, pets_allowed=True), colors=((240, 190, 150), (40, 90, 60))),
    dict(author="stefan@demo.rs", name="Rtanj – uspon na Šiljak", mountain_range="Rtanj",
         trail_type="USPON_NA_VRH", length_km=8.5, elevation_gain_m=760, highest_point_m=1565,
         peak_latitude=43.7758, peak_longitude=21.8938, season="PROLECE", start_time_of_day="JUTRO",
         estimated_duration_min=270, difficulty="ZAHTEVNA", recommended_group_size="2-6",
         equipment="Planinarske cipele sa dobrim đonom, štapovi, 1,5 l vode",
         steps=["Planinarski dom Rtanj – Kapela kroz bukovu šumu", "Strmi kameniti deo do vrha Šiljak (1565 m)"],
         tags=dict(is_marked=True, has_mountain_hut=True), colors=((200, 160, 200), (90, 80, 60))),
    dict(author="milan@demo.rs", name="Suva planina – grebenom do Trema", mountain_range="Suva planina",
         trail_type="GREBENSKA", length_km=14.0, elevation_gain_m=1100, highest_point_m=1810,
         peak_latitude=43.1714, peak_longitude=22.1889, season="LETO", start_time_of_day="RANO_JUTRO",
         estimated_duration_min=420, difficulty="ZAHTEVNA", recommended_group_size="2-6",
         equipment="Planinarske cipele, dosta vode (nema izvora na grebenu), zaštita od sunca",
         steps=["Bojanine vode – Golemo stražište", "Grebenom preko Litice", "Završni uspon na Trem (1810 m)"],
         tags=dict(is_marked=True), colors=((150, 190, 230), (100, 110, 90))),
    dict(author="stefan@demo.rs", name="Zlatibor – Tornik oko jezera Ribnica", mountain_range="Zlatibor",
         trail_type="KRUZNA", length_km=10.0, elevation_gain_m=420, highest_point_m=1496,
         peak_latitude=43.6556, peak_longitude=19.6583, season="CELA_GODINA", start_time_of_day="JUTRO",
         estimated_duration_min=210, difficulty="LAKA", recommended_group_size="1-12",
         equipment="Patike ili lake planinarske cipele, voda",
         steps=["Jezero Ribnica – šumski put ka Torniku", "Vrh Tornik (1496 m) – vidikovac", "Povratak pored jezera"],
         tags=dict(is_marked=True, has_water_source=True, kid_friendly=True, pets_allowed=True),
         colors=((170, 210, 190), (70, 120, 70))),
    dict(author="jelena@demo.rs", name="Golija – Jankov kamen", mountain_range="Golija",
         trail_type="USPON_NA_VRH", length_km=11.0, elevation_gain_m=640, highest_point_m=1833,
         peak_latitude=43.3392, peak_longitude=20.2864, season="JESEN", start_time_of_day="JUTRO",
         estimated_duration_min=300, difficulty="SREDNJA", recommended_group_size="2-8",
         equipment="Planinarske cipele, kabanica, voda",
         steps=["Odvraćenica – kroz bukove šume", "Livade ispod vrha", "Jankov kamen (1833 m)"],
         tags=dict(is_marked=True, has_water_source=True), colors=((230, 170, 120), (110, 80, 50))),
    dict(author="stefan@demo.rs", name="Fruška gora – Crveni čot stazom uz potok", mountain_range="Fruška gora",
         trail_type="UZ_REKU", length_km=9.0, elevation_gain_m=300, highest_point_m=539,
         peak_latitude=45.1564, peak_longitude=19.7053, season="PROLECE", start_time_of_day="PODNE",
         estimated_duration_min=180, difficulty="LAKA", recommended_group_size="1-20",
         equipment="Udobna obuća, voda",
         steps=["Iriški venac – staza uz potok", "Crveni čot (539 m), najviši vrh Fruške gore"],
         tags=dict(kid_friendly=True, pets_allowed=True, has_water_source=True), colors=((190, 220, 170), (60, 100, 50))),
]

# (email planinara, indeks staze, ocena)
RATINGS = [
    ("marija@demo.rs", 0, 5), ("nikola@demo.rs", 0, 5), ("ivana@demo.rs", 0, 4), ("luka@demo.rs", 0, 5),
    ("marija@demo.rs", 1, 4), ("nikola@demo.rs", 1, 5), ("ivana@demo.rs", 1, 4),
    ("marija@demo.rs", 2, 5), ("luka@demo.rs", 2, 4),
    ("nikola@demo.rs", 3, 3), ("ivana@demo.rs", 3, 4), ("jelena@demo.rs", 3, 3),
    ("marija@demo.rs", 4, 4), ("stefan@demo.rs", 4, 5),
    ("ivana@demo.rs", 5, 3), ("luka@demo.rs", 5, 4), ("milan@demo.rs", 5, 3),
    ("nikola@demo.rs", 6, 5), ("milan@demo.rs", 6, 4),
    ("ivana@demo.rs", 7, 3), ("jelena@demo.rs", 7, 4),
]

# (email, indeks staze, pre koliko dana, trajanje u min, km, vreme)
HIKES = [
    ("marija@demo.rs", 0, 40, 315, 12.4, "SUNCANO"), ("nikola@demo.rs", 0, 35, 290, 12.6, "OBLACNO"),
    ("milan@demo.rs", 0, 60, 300, 12.5, "SUNCANO"), ("ivana@demo.rs", 0, 20, 345, 12.5, "MAGLA"),
    ("luka@demo.rs", 0, 12, 330, 12.4, "SUNCANO"),
    ("marija@demo.rs", 1, 90, 340, 16.0, "SNEG"), ("ivana@demo.rs", 1, 50, 365, 16.2, "OBLACNO"),
    ("jelena@demo.rs", 1, 100, 350, 16.0, "SUNCANO"),
    ("luka@demo.rs", 2, 8, 110, 6.0, "SUNCANO"), ("jelena@demo.rs", 2, 30, 105, 6.1, "OBLACNO"),
    ("nikola@demo.rs", 3, 25, 250, 8.4, "KISA"), ("stefan@demo.rs", 3, 70, 240, 8.5, "SUNCANO"),
    ("stefan@demo.rs", 4, 45, 410, 14.0, "SUNCANO"),
    ("ivana@demo.rs", 5, 15, 200, 10.0, "SUNCANO"),
    ("nikola@demo.rs", 6, 22, 290, 11.0, "MAGLA"),
]

COMMENTS = [
    ("marija@demo.rs", 0, "Predivan pogled sa vrha", "Bili smo krajem jula. Staza je odlično markirana, a voda na Ravnom sinjcu je ledena."),
    ("nikola@demo.rs", 0, "Krenuti rano", "Posle podneva često duva jak vetar na grebenu, preporučujem polazak pre 7h."),
    ("ivana@demo.rs", 1, "Lepa kružna tura", "Deo preko skijaških staza je malo dosadan, ali vidik sa Pančićevog vrha nadoknadi sve."),
    ("luka@demo.rs", 2, "Za celu porodicu", "Išli smo sa decom od 6 i 9 godina, bez problema. Zalazak sunca nad Drinom je nestvaran."),
    ("nikola@demo.rs", 3, "Strmo pred vrh", "Poslednjih 300 m su kamen i sipar, štapovi obavezni. Kod kapele odličan odmor."),
]

FOLLOWS = [("marija@demo.rs", 0), ("nikola@demo.rs", 0), ("marija@demo.rs", 3), ("ivana@demo.rs", 1)]
FAVORITES = [("marija@demo.rs", 0), ("marija@demo.rs", 2), ("nikola@demo.rs", 0), ("ivana@demo.rs", 1),
             ("luka@demo.rs", 2), ("luka@demo.rs", 0), ("ivana@demo.rs", 5)]


def make_image(path, title, sky, mountain, seed):
    """Jednostavna ilustracija planine (da demo staze imaju sliku i bez interneta)."""
    rnd = random.Random(seed)
    width, height = 1200, 675
    img = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(img)
    for y in range(height):
        k = y / height
        draw.line([(0, y), (width, y)], fill=tuple(int(c * (1 - 0.35 * k) + 255 * 0.12 * k) for c in sky))
    sun_x = rnd.randint(150, width - 150)
    draw.ellipse([(sun_x - 45, 70), (sun_x + 45, 160)], fill=(255, 236, 170))
    for layer in range(3):
        shade = tuple(max(0, int(c * (1.15 - 0.25 * layer))) for c in mountain)
        base = 420 + layer * 90
        points = [(0, height), (0, base - 60)]
        x, up = 0, True
        while x < width:
            x += rnd.randint(110, 230)
            peak = base - (rnd.randint(170, 300) - layer * 60 if up else rnd.randint(20, 80))
            points.append((min(x, width), peak))
            up = not up
        points += [(width, base - 40), (width, height)]
        draw.polygon(points, fill=shade)
        if layer == 0:
            for i in range(1, len(points) - 2):
                px, py = points[i]
                if py < base - 200:
                    draw.polygon([(px, py), (px - 34, py + 42), (px - 10, py + 34), (px + 8, py + 46), (px + 34, py + 40)],
                                 fill=(245, 248, 250))
    img.save(path, "JPEG", quality=85)


def main():
    app = create_app(start_background=False)
    with app.app_context():
        if User.query.filter_by(email=USERS[0][2]).first():
            print("Demo podaci već postoje – ništa nije promenjeno.")
            return

        users = {}
        for i, (first, last, email, gender, role) in enumerate(USERS):
            user = User(first_name=first, last_name=last, email=email, gender=gender, role=role,
                        birth_date=date(1985 + i * 2, 1 + i, 10 + i), country="Srbija",
                        street=["Knez Mihailova", "Bulevar oslobođenja", "Nemanjina", "Cara Dušana",
                                "Vojvode Stepe", "Njegoševa", "Kralja Petra"][i], street_number=str(5 + i * 3))
            user.set_password(PASSWORD)
            db.session.add(user)
            users[email] = user
        db.session.flush()
        db.session.add(RoleRequest(user_id=users["luka@demo.rs"].id))   # zahtev koji ceka admina

        folder = os.path.join(Settings.UPLOAD_FOLDER, "trails")
        os.makedirs(folder, exist_ok=True)
        trails = []
        for i, data in enumerate(TRAILS):
            data = dict(data)
            steps, tags, colors = data.pop("steps"), data.pop("tags"), data.pop("colors")
            author = users[data.pop("author")]
            filename = "demo_%d.jpg" % (i + 1)
            make_image(os.path.join(folder, filename), data["name"], colors[0], colors[1], i)
            trail = Trail(author_id=author.id, image="trails/" + filename, **data, **tags)
            trail.steps = [TrailStep(step_order=n + 1, description=s) for n, s in enumerate(steps)]
            db.session.add(trail)
            trails.append(trail)
        db.session.flush()

        for email, idx, value in RATINGS:
            db.session.add(Rating(user_id=users[email].id, trail_id=trails[idx].id, value=value))
        for email, idx in FAVORITES:
            db.session.add(Favorite(user_id=users[email].id, trail_id=trails[idx].id))
        for email, idx in FOLLOWS:
            db.session.add(TrailFollow(user_id=users[email].id, trail_id=trails[idx].id))
        for email, idx, title, text in COMMENTS:
            db.session.add(Comment(user_id=users[email].id, trail_id=trails[idx].id, title=title, text=text))
        today = date.today()
        for email, idx, days_ago, minutes, km, weather in HIKES:
            db.session.add(HikeLog(user_id=users[email].id, trail_id=trails[idx].id,
                                   hike_date=today - timedelta(days=days_ago), duration_min=minutes,
                                   distance_km=km, weather=weather))
        db.session.commit()
        cache_service.invalidate_trail_lists()

        print("Demo podaci su upisani:")
        print("  korisnika: %d, staza: %d, ocena: %d, prelazaka: %d, komentara: %d"
              % (len(USERS), len(TRAILS), len(RATINGS), len(HIKES), len(COMMENTS)))
        print("  autori:    milan@demo.rs, jelena@demo.rs, stefan@demo.rs")
        print("  planinari: marija@demo.rs, nikola@demo.rs, ivana@demo.rs, luka@demo.rs (Luka ima zahtev za autora)")
        print("  lozinka za sve: %s   |   administrator: %s / %s" % (PASSWORD, Settings.ADMIN_EMAIL, Settings.ADMIN_PASSWORD))


if __name__ == "__main__":
    main()
