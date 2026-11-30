# Uputstvo – pokretanje i testiranje

Pisano za **Windows** (terminal u VS Code-u). Python 3.9 se pokreće preko `py -3.9`.

---

## A. Svakodnevno pokretanje projekta

Potrebna su **3 terminala** u VS Code-u (Terminal → New Terminal, pa **+** za svaki sledeći).
Prvo upali **Docker Desktop** i sačekaj da piše *Engine running*.

**Terminal 1 – baza, Redis i mejl server** (folder `DRS_TIM18`):
```
docker compose up -d
```

**Terminal 2 – Engine:**
```
cd engine
py -3.9 -m pipenv run python app.py
```
Provera: http://localhost:5000/api/health → `{"status": "ok"}`

**Terminal 3 – Client:**
```
cd client
npm run dev
```
Aplikacija: http://localhost:5173 · Poslati mejlovi: **http://localhost:8025**

Administrator: `admin@planinari.rs` / `Admin1234`

Gašenje: **Ctrl + C** u terminalima 2 i 3, pa `docker compose down`.

---

## B. Prvo pokretanje (samo jednom na novom računaru)

1. Instalirati: Python 3.9 (https://www.python.org/ftp/python/3.9.13/python-3.9.13-amd64.exe, **bez** „Add to PATH“), Docker Desktop, Node.js 20+, Git.
2. `py -3.9 -m pip install pipenv`
3. U folderu `engine`:
   ```
   copy .env.example .env
   py -3.9 -m pipenv install --python C:\Users\<KORISNIK>\AppData\Local\Programs\Python\Python39\python.exe
   ```
4. U folderu `client`:
   ```
   copy .env.example .env
   npm install
   ```

---

## C. Ubacivanje nove etape (novi zip)

1. Ugasi Engine i Client (**Ctrl + C**).
2. Raspakuj zip, uđi u raspakovani folder `DRS_TIM18`, označi sve unutra (Ctrl + A), kopiraj (Ctrl + C).
3. Nalepi u svoj folder `DRS_TIM18` i izaberi **Replace the files in the destination**.
   Fajlovi `.env` i folder `.git` nisu u zipu, pa ostaju netaknuti.
4. Ako etapa uvodi nove biblioteke (piše u poglavlju te etape), pokreni:
   - u folderu `engine`: `py -3.9 -m pipenv install`
   - u folderu `client`: `npm install`
5. Pokreni sve kao u delu A.
6. Kad testiranje prođe, pošalji na GitHub (iz foldera `DRS_TIM18`):
   ```
   git pull
   git add .
   git commit -m "Etapa X: kratak opis"
   git push
   ```

---

## D. Testiranje – Etapa 1 (prijava i registracija)

1. Prazna registracija → poruke ispod svih polja.
2. Ispravna registracija (npr. `ana@test.rs` / `Planina1`) → prebacuje na prijavu.
3. Ista registracija ponovo → „Korisnik sa ovom email adresom već postoji.“
4. Prijava → početna stranica, uloga **Planinar**; F5 ostavlja korisnika prijavljenog.
5. Tri pogrešne lozinke → blokada 15 min sa odbrojavanjem. Redis:
   ```
   docker exec -it drs_redis redis-cli KEYS "*"
   docker exec -it drs_redis redis-cli TTL login:block:ana@test.rs
   docker exec -it drs_redis redis-cli DEL login:block:ana@test.rs
   ```
6. Odjava → ključ `jwt:blocklist:...` u Redis-u, početna više nije dostupna.

---

## E. Testiranje – Etapa 2 (profil, uloge, admin, mejl, WebSocket)

**Nove biblioteke:** u folderu `engine` jednom pokreni `py -3.9 -m pipenv install` (dodat je `flask-sock` za WebSocket).
U `client` nema novih biblioteka.

Za testiranje su potrebna **dva prozora browsera istovremeno**:
- običan Chrome prozor → prijavljen **administrator**
- **Incognito** prozor (Ctrl + Shift + N) → prijavljen **planinar**

Dva različita korisnika ne mogu biti prijavljena u istom prozoru, jer dele isti token.

### E.1 Profil (planinar, Incognito prozor)
1. Prijavi se kao planinar (npr. `ana@test.rs`) i klikni na svoje ime gore desno → stranica **Moj profil**.
2. **Profilna slika:** *Dodaj sliku* → izaberi neku sliku sa računara (JPG/PNG, do 5 MB). Pojavljuje se u profilu i u meniju gore.
   Probaj i neki fajl koji nije slika (npr. `.txt` ili `.pdf`) → poruka o grešci.
3. **Lični podaci:** promeni npr. državu → *Sačuvaj izmene* → zelena poruka. Osveži stranicu (F5): izmena je ostala.
   Obriši ime pa sačuvaj → poruka „Polje je obavezno.“
4. **Promena lozinke:** pogrešna trenutna lozinka → „Trenutna lozinka nije ispravna.“
   Zatim ispravno promeni lozinku, odjavi se i prijavi novom lozinkom.

### E.2 Zahtev za ulogu autora – real-time (oba prozora)
1. U običnom prozoru prijavi se kao **admin** → **Admin panel**. Gore desno treba da piše zeleno **Uživo (WebSocket)**.
2. Postavi prozore jedan pored drugog.
3. U Incognito prozoru (planinar), na profilu klikni **Pošalji zahtev za ulogu autora**.
4. **Bez osvežavanja** kod admina se odmah pojavljuje novi zahtev (žuto osvetljen), obaveštenje dole desno, a broj „zahteva na čekanju“ se povećava.

### E.3 Odbijanje sa razlogom
1. Admin klikne **Odbij**, pa odmah **Potvrdi odbijanje** bez teksta → „Unesite razlog odbijanja.“
2. Upiše razlog (npr. „Dopunite profil pa pošaljite ponovo.“) → **Potvrdi odbijanje**.
3. Planinar odmah dobija crveno obaveštenje sa razlogom, a na profilu piše da je zahtev odbijen, uz razlog.
4. Otvori **http://localhost:8025** (Mailpit) → stigao je mejl „Zahtev za ulogu autora je odbijen“ sa razlogom.

### E.4 Odobravanje
1. Planinar klikne **Pošalji novi zahtev**.
2. Admin klikne **Odobri**.
3. Planinar **bez osvežavanja** dobija zeleno obaveštenje, a oznaka uloge gore u meniju se menja u **Autor**.
4. U Mailpit-u je stigao mejl „Zahtev za ulogu autora je odobren“.
5. U terminalu Engine-a vide se linije kao `[email pid=12345] Poslat mejl na ...`. Broj `pid` je ID **zasebnog procesa** koji je poslao mejl, tako da HTTP zahtev nije čekao na slanje.

### E.5 Korisnici (admin)
1. Admin → tab **Korisnici**: lista svih korisnika, uz pretragu po imenu ili emailu.
2. Registruj novog korisnika u Incognito prozoru → kod admina se odmah pojavljuje u listi.
3. Prijavi tog novog korisnika u Incognito prozoru, pa ga admin obriše (**Obriši** → potvrdi).
   Obrisani korisnik se **automatski odjavljuje** i vidi poruku „Nalog je obrisan“.
4. Administrator nema dugme za brisanje kod sebe niti kod drugih administratora.

---

## Česti problemi

| Problem | Rešenje |
|---|---|
| `port is already allocated` | neki drugi kontejner ili program koristi port: `docker ps` i `netstat -ano \| findstr "3307"` |
| `ModuleNotFoundError` pri pokretanju Engine-a | u folderu `engine` pokreni `py -3.9 -m pipenv install` |
| `Server nije dostupan...` u aplikaciji | Engine (terminal 2) nije pokrenut ili je pao |
| `Keš servis (Redis) trenutno nije dostupan.` | Docker Desktop nije upaljen ili nije pokrenut `docker compose up -d` |
| Admin panel stalno piše „Povezivanje...“ | Engine nije pokrenut; ili aplikacija nije otvorena na `localhost:5173` (WebSocket prima samo tu adresu) |
| Mejl ne stiže u Mailpit | proveri da `drs_mailpit` radi (`docker compose ps`) i pogledaj grešku `[email ...]` u terminalu Engine-a |
