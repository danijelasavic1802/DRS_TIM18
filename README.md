# Platforma za razmenu planinarskih staza i uspona – DRS TIM 18

Projekat iz predmeta **Distribuirani računarski sistemi 2026/2027**.

## Arhitektura

| Komponenta | Tehnologija | Folder |
|---|---|---|
| Client | React + Vite | `client/` |
| Engine | Python 3.9, Flask, SQLAlchemy, JWT | `engine/` |
| Database | MySQL 8 (Docker) | `docker-compose.yml` |
| Keš | Redis 7 (Docker) | `docker-compose.yml` |
| Test mejl server | Mailpit (Docker) | `docker-compose.yml` |

## Struktura projekta

```
DRS_TIM18/
├── docker-compose.yml        # ceo sistem (6 kontejnera)
├── docker-compose.dev.yml    # samo MySQL, Redis, Mailpit (razvoj / računar A)
├── docker-compose.engine.yml # Engine + worker na drugom računaru (B)
├── docker-compose.client.yml # Client na drugom računaru (C)
├── engine/                   # Flask aplikacija (Engine)
│   ├── app.py                # pokretanje i create_app()
│   ├── config.py             # db, ma, jwt, redis_client (kao na vežbama)
│   ├── settings.py           # podešavanja iz .env
│   ├── Pipfile               # biblioteke (pipenv)
│   ├── model/                # SQLAlchemy modeli (tabele)
│   ├── routes/               # Blueprint-ovi sa REST rutama
│   ├── schemas/              # validacija ulaznih podataka (marshmallow)
│   ├── services/             # poslovna logika (Redis, imejl proces, real-time, slike...)
│   ├── uploads/              # otpremljene slike (ne ide na GitHub)
│   ├── assets/fonts/         # DejaVu font za PDF (srpska latinica)
│   └── worker.py             # zaseban proces: periodična provera nevremena
│   └── utils/                # dekoratori, obrada grešaka
└── client/                   # React aplikacija (Client)
    └── src/
        ├── api/              # pozivi ka Engine-u (axios)
        ├── components/       # zajedničke komponente
        ├── context/          # AuthContext (prijavljeni korisnik)
        ├── pages/            # stranice
        └── utils/            # validacija i konstante
```

## Pokretanje celog sistema u Docker-u

```bash
docker compose up -d --build
docker compose exec engine python seed_demo.py     # test podaci (jednom)
```
Aplikacija: http://localhost:8080 · Mejlovi: http://localhost:8025 · Više računara: `UPUTSTVO.md`, deo J.

| Kontejner | Uloga |
|---|---|
| `drs_mysql` | MySQL 8 baza |
| `drs_redis` | Redis keš (keš, blokade, crna lista tokena, circuit breaker, pub/sub) |
| `drs_mailpit` | test SMTP server |
| `drs_engine` | Flask + gunicorn (2 procesa) |
| `drs_weather_worker` | zaseban proces – provera nevremena |
| `drs_client` | React build iza nginx-a (prosleđuje `/api` i `/ws` Engine-u) |

## Pokretanje za razvoj (detaljno u `UPUTSTVO.md`)

```bash
# 1. baza, redis i mejl server
docker compose -f docker-compose.dev.yml up -d

# 2. engine
cd engine
copy .env.example .env          # (Mac/Linux: cp .env.example .env)
py -3.9 -m pipenv install
py -3.9 -m pipenv run python app.py

# 3. client (u novom terminalu)
cd client
copy .env.example .env
npm install
npm run dev
```

Klijent (razvoj): http://localhost:5173 · Engine: http://localhost:5000/api/health · Mejlovi: http://localhost:8025

Početni administrator: `admin@planinari.rs` / `Admin1234`

## Status po etapama

- [x] **Etapa 1** – struktura, modeli baze, registracija, JWT prijava, blokada nakon 3 neuspešna pokušaja (Redis), odjava (crna lista tokena u Redis-u), validacija na klijentu i serveru
- [x] **Etapa 2** – izmena profila i profilna slika, promena lozinke, zahtev za ulogu autora, administratorski panel (korisnici, odobravanje/odbijanje uz razlog), imejl obaveštenja iz zasebnog procesa, real-time događaji preko WebSocket-a (Redis pub/sub)
- [x] **Etapa 3** – planinarske staze (objavljivanje, izmena i brisanje samo od strane autora, deonice, oznake, slika, koordinate vrha), pretraga i filteri, ocene 1–5, omiljene, komentari sa slikom i imejlom autoru, Redis keš najpopularnijih staza sa TTL-om i invalidacijom
- [x] **Etapa 4** – dnevnik prelazaka (dodavanje, izmena, brisanje, slika), lista prelazaka i rekordni prelazak, praćenje staze sa real-time obaveštenjima i listom obaveštenja (zvonce), profil autora (najviši osvojeni vrh, prosečna ocena), Redis keš top liste autora
- [x] **Etapa 5** – uslovi na vrhu (Open-Meteo, poziva ga samo Engine), keš prognoze (30 min) + rezervna kopija (6 h), circuit breaker sa tri stanja u Redis-u, worker proces za upozorenja o nevremenu (real-time + lista obaveštenja, bez ponavljanja)
- [x] **Etapa 6** – statistika za administratora (korisnici, autori, planinari, staze, prelasci), PDF izveštaj (top 5 autora po prosečnoj oceni, najposećeniji masiv, ukupan broj prelazaka) generisan u zasebnom procesu, uz obaveštenje preko WebSocket-a
- [x] **Etapa 7** – Dockerfile za Engine (gunicorn) i Client (nginx), docker-compose za ceo sistem, worker kao zaseban kontejner, pokretanje na više računara, skripta sa test podacima
