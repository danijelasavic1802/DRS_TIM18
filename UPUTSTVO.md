# Uputstvo – pokretanje i testiranje

Pisano za **Windows** (terminal u VS Code-u). Python 3.9 se pokreće preko `py -3.9`.

---

## A. Svakodnevno pokretanje projekta

Potrebna su **3 terminala** u VS Code-u (Terminal → New Terminal, pa **+** za svaki sledeći).
Prvo upali **Docker Desktop** i sačekaj da piše *Engine running*.

**Terminal 1 – baza, Redis i mejl server** (folder `DRS_TIM18`):
```
docker compose -f docker-compose.dev.yml up -d
```
(Od etape 7 `docker compose up` bez `-f` podiže **ceo sistem** u Docker-u – vidi deo J.)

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

Gašenje: **Ctrl + C** u terminalima 2 i 3, pa `docker compose -f docker-compose.dev.yml down`.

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

## F. Testiranje – Etapa 3 (staze, ocene, omiljene, komentari, keš)

**Nove biblioteke:** nema. Posle zamene fajlova samo ponovo pokreni Engine i Client.

Potrebna su dva korisnika: **autor** (npr. Ana, kojoj je u etapi 2 odobrena uloga autora) i neki **planinar**.
Opet koristi običan prozor + **Incognito** prozor.

### F.1 Objavljivanje staze (autor)
1. Prijavi se kao autor → u meniju **Moje staze** → **+ Objavi stazu**.
2. Klikni **Objavi stazu** na dnu prazne forme → crvene poruke ispod svih obaveznih polja.
3. Popuni formu, npr.:
   - Naziv: `Stara planina – uspon na Midžor sa Babinog zuba`, masiv: `Stara planina` (nudi predloge dok kucaš)
   - Tip: *Uspon na vrh*, težina: *Zahtevna*, sezona: *Leto*, polazak: *Rano jutro*
   - Dužina `12.5`, uspon `850`, najviša tačka `2169`, trajanje `5` h `30` min, grupa od `2` do `8`
   - Koordinate vrha: `43.394722` i `22.6775` → link **Proveri tačku na mapi** otvara tu tačku na OpenStreetMap-u
   - Deonice: dodaj 2–3 sa **+ Dodaj deonicu**, a strelicama ↑ ↓ menjaš redosled
   - Oprema, nekoliko oznaka (Markirana staza, Izvor vode...) i **slika staze** (obavezna)
4. **Objavi stazu** → otvara se stranica staze sa svim podacima.
5. Autor vidi dugmad **Izmeni stazu** i **Obriši**, ali ne vidi ocenjivanje (svoju stazu ne može da oceni).
6. **Izmeni stazu** → forma je popunjena postojećim podacima. Promeni npr. najvišu tačku → **Sačuvaj izmene**.

### F.2 Drugi korisnik (Incognito)
1. Prijavi se kao planinar → u meniju **nema** „Moje staze“ ni „Objavi stazu“.
2. **Staze** → lista sa karticama. Probaj pretragu (kucaj „Midžor“) i filtere (masiv, težina, tip, sezona, sortiranje).
3. Otvori stazu:
   - **ocena:** klik na 4. zvezdicu → „Ocenili ste ovu stazu sa 4.“ Prosek gore se menja;
   - **♡ Dodaj u omiljene** → staza se pojavljuje u meniju **Omiljene**;
   - **komentar:** prazan → greške; zatim naslov, tekst i (opciono) slika → **Objavi komentar**.
4. Otvori **http://localhost:8025** → autor staze je dobio mejl „Novi komentar na stazi …“, sa imenom komentatora, naslovom i tekstom.
5. Ukucaj ručno adresu `localhost:5173/trails/1/edit` → planinar biva vraćen na početnu, jer stazu menja samo autor.

### F.3 Redis keš najpopularnijih staza (za odbranu)
1. Na **Početnoj** je lista „Najpopularnije staze“, a desno oznaka:
   - **🗄️ iz baze (sada upisano u keš)** – podaci su pročitani iz MySQL-a i upisani u Redis
   - **⚡ iz Redis keša** – posle **F5**, podaci stižu direktno iz Redis-a
2. Pogledaj ključ i njegovo preostalo trajanje (TTL, 600 s = 10 min):
   ```
   docker exec -it drs_redis redis-cli TTL cache:trails:popular
   ```
3. **Invalidacija:** oceni neku stazu (ili je dodaj u omiljene, objavi novu ili obriši) pa se vrati na Početnu → opet piše **iz baze**, jer je keš obrisan čim su se podaci promenili.
   Isto vidiš i ovde (posle promene ključ ne postoji → `(integer) -2`):
   ```
   docker exec -it drs_redis redis-cli TTL cache:trails:popular
   ```

### F.4 Brisanje staze (autor)
Na stranici svoje staze → **Obriši** → potvrdi. Staza nestaje iz liste zajedno sa ocenama, komentarima i slikama.

### F.5 Prijava u dva obična prozora
Ako se u dva **obična** prozora istog browsera prijaviš kao dva različita korisnika, prvi prozor sada **automatski prelazi** na novog korisnika (token je zajednički). Za rad sa dva korisnika i dalje koristi **Incognito**.

---

## G. Testiranje – Etapa 4 (dnevnik prelazaka, praćenje, obaveštenja, profil autora)

**Nove biblioteke:** nema.

Potrebna su dva prozora: običan i **Incognito**, npr. Marko (planinar) i Ana (autorka staze).

### G.1 Praćenje staze i real-time obaveštenje
1. **Marko** (Incognito) otvori stazu Midžor → u desnoj kartici klikne **🔔 Prati stazu**. Ispod piše „Pratilaca: 1“.
2. **Ana** (običan prozor) otvori istu stazu → u delu **Prelasci staze** klikne **+ Zabeleži prelazak**.
   - Prvo klikne **Zabeleži prelazak** sa praznim poljima → greške.
   - Zatim unese datum, vreme (npr. `5` h `10` min), distancu `12.4`, vremenske uslove *Sunčano* i, po želji, sliku → **Zabeleži prelazak**.
3. Kod **Marka**, bez osvežavanja:
   - dole desno izlazi obaveštenje „Novi prelazak: … Ana … je prešla stazu za 5 h 10 min. Novi rekord staze!“
   - na **zvoncu 🔔** gore u meniju pojavljuje se crveni broj
   - lista **Prelasci staze** sama se osvežava i prikazuje Anin prelazak sa oznakom 🏆
4. Marko klikne na zvonce → lista obaveštenja → klik na obaveštenje ga vodi na stazu i označava ga kao pročitano.
5. Obaveštenja se **čuvaju u bazi**: Marko se odjavi, Ana zabeleži još jedan prelazak, Marko se ponovo prijavi → obaveštenje ga čeka u zvoncu.

### G.2 Rekord i dnevnik
1. Marko zabeleži **brži** prelazak (npr. `4` h `50` min) → žuta traka 🏆 „Rekordni (najbrži) prelazak“ sada pokazuje njega.
2. U meniju **Dnevnik** → svi Markovi prelasci, sa ukupnim brojem kilometara i vremena.
   - **Izmeni** → promeni vreme ili sliku → **Sačuvaj izmene**
   - **Obriši** → zapis nestaje, a rekord se ponovo računa
3. Kod tuđih prelazaka nema dugmadi Izmeni ni Obriši.
4. **🔕 Prestani da pratiš** → nova obaveštenja za tu stazu više ne stižu.

### G.3 Profil autora
1. Na stranici staze klikni ime autora (pod „Autor staze“) → profil autora:
   - datum pridruživanja platformi, broj objavljenih staza, prosečna ocena svih njegovih staza
   - **najviši osvojeni vrh** = najveća nadmorska visina među stazama koje je **on** zabeležio u dnevniku
   - lista svih staza koje je objavio

### G.4 Keš top liste autora (Redis)
1. Na **Početnoj**, ispod popularnih staza, nalazi se lista **Top autori** sa oznakom „iz baze“, odnosno posle F5 „iz Redis keša“.
2. ```
   docker exec -it drs_redis redis-cli TTL cache:authors:top
   ```
3. Nova ocena bilo koje staze briše i ovaj keš (`TTL` vraća `-2`), pa se lista ponovo računa iz baze.

---

## H. Testiranje – Etapa 5 (uslovi na vrhu, keš, circuit breaker, nevreme)

**Nove biblioteke:** u folderu `engine` jednom pokreni `py -3.9 -m pipenv install` (dodat je `requests` za poziv vremenskog API-ja).

Posle pokretanja Engine-a, u njegovom terminalu treba da vidiš i liniju:
`[worker pid=...] Pokrenut. Provera na svakih 1800 s.`
To je **zaseban proces** koji proverava nevreme. Pokreće ga Engine sam, pa ne treba novi terminal.

### H.1 Uslovi na vrhu
1. Otvori stazu (npr. Midžor) → desno je kartica **⛰️ Uslovi na vrhu (2169 m)**: trenutna temperatura, vetar (i udari), padavine, vidljivost i prognoza za **naredna 3 dana**.
   Podaci su za visinu vrha, ne za podnožje (Engine šalje i nadmorsku visinu).
2. Na dnu kartice piše izvor podataka:
   - **sveže sa Open-Meteo API-ja**: prvo otvaranje
   - **iz Redis keša**: posle F5 (keš traje 30 min)
3. Redis:
   ```
   docker exec -it drs_redis redis-cli KEYS "weather:*"
   docker exec -it drs_redis redis-cli TTL weather:43.39:22.68
   docker exec -it drs_redis redis-cli TTL weather:backup:43.39:22.68
   ```
   Ključ čine koordinate zaokružene na 2 decimale (staze sa istim vrhom dele zapis). Glavni keš ima TTL do 1800 s, a rezervna kopija do 21600 s (6 h).

### H.2 Circuit breaker (za odbranu)
1. Admin → **Admin panel** → tab **Vremenska prognoza**. Levo je stanje breaker-a: **ZATVOREN** (zeleno).
2. Klikni **Simuliraj nedostupnost API-ja** (dugme postaje crveno), pa **Obriši svež keš prognoze**.
3. U drugom prozoru (planinar) otvori stazu i pritisni **F5 pet puta**:
   - kartica pokazuje žuto upozorenje „podaci možda nisu aktuelni“ i izvor **rezervna kopija**, a ostatak stranice radi normalno
   - kod admina se broj grešaka penje 1/5, 2/5 … i posle 5 breaker postaje **OTVOREN** (crveno), sa odbrojavanjem 60 s
4. Dok je OTVOREN, Engine uopšte ne zove API, nego odmah vraća rezervnu kopiju.
5. Klikni **isključi** (simulaciju). Posle 60 s breaker postaje **POLUOTVOREN** (narandžasto). Sledeći F5 kod planinara je probni poziv: uspeva, pa breaker postaje **ZATVOREN**, a izvor opet **sveže sa API-ja**.
6. Stanje breaker-a u Redis-u:
   ```
   docker exec -it drs_redis redis-cli GET cb:weather:failures
   docker exec -it drs_redis redis-cli TTL cb:weather:open
   ```

### H.3 Upozorenje o nevremenu (worker)
Worker na svakih 30 min proverava staze koje neko **prati**. Pragovi su u `engine/.env` i isti su za sve staze (vetar iznad 60 km/h, obilne padavine, grmljavina).

Pošto pravo nevreme verovatno neće biti najavljeno baš u trenutku testiranja, za demonstraciju privremeno spusti prag vetra:
1. U `engine/.env` promeni `STORM_WIND_KMH=60` u `STORM_WIND_KMH=5`, sačuvaj i restartuj Engine (Ctrl + C, pa ponovo pokreni).
2. Planinar (Incognito) otvori Midžor i klikne **🔔 Prati stazu**.
3. Admin → Vremenska prognoza → **⛈️ Pokreni proveru odmah** (provera se pokreće u zasebnom procesu, pa ne moraš da čekaš 30 min).
4. Planinaru za nekoliko sekundi, bez osvežavanja, stiže crveno upozorenje „Upozorenje o nevremenu: … jak vetar (vetar do XX km/h)“, a zvonce dobija broj.
5. Ponovo klikni **Pokreni proveru odmah** → **novo upozorenje NE stiže**, jer se isto upozorenje šalje samo jednom:
   ```
   docker exec -it drs_redis redis-cli KEYS "storm:sent:*"
   ```
6. Upozorenje je sačuvano i u bazi: planinar koji nije bio prijavljen vidi ga u zvoncu pri sledećoj prijavi.
7. **Vrati `STORM_WIND_KMH=60`** u `.env` i restartuj Engine.

---

## I. Testiranje – Etapa 6 (statistika i PDF izveštaj)

**Nove biblioteke:** u folderu `engine` jednom pokreni `py -3.9 -m pipenv install` (dodat je `reportlab` za PDF).

### Brza zamena fajlova (preporučeno)
Ugasi Engine i Client, pa iz foldera `DRS_TIM18` pokreni (sa tačnim imenom zipa):
```
tar -xf "%USERPROFILE%\Downloads\DRS_TIM18_etapa1-6.zip" -C "%USERPROFILE%\Desktop"
```

### I.1 Statistika
Admin → **Admin panel**: na vrhu su kartice sa ukupnim brojem korisnika, planinara, autora, staza i prelazaka.

### I.2 PDF izveštaj (zaseban proces)
1. Admin panel → tab **Izveštaji (PDF)**: pregled podataka koji ulaze u izveštaj:
   - top 5 autora po prosečnoj oceni (lista se čita iz Redis keša `cache:authors:top`)
   - najposećeniji planinski masiv (masiv sa najviše zabeleženih prelazaka) i tabela po masivima
   - ukupan broj zabeleženih prelazaka
2. Klikni **📄 Generiši PDF izveštaj**. Stranica se ne blokira: u listi „Generisani izveštaji“ piše **U izradi...**
3. Za sekund-dva stiže obaveštenje **„PDF izveštaj je spreman“** (WebSocket), a status prelazi u **Spreman**, uz broj procesa koji je napravio PDF.
4. U terminalu Engine-a vidi se linija `[izvestaj pid=...] PDF je spreman: ...uploads\reports\....pdf`. `pid` se razlikuje od Engine-ovog, jer je PDF napravio **zaseban proces**.
5. Klikni **⬇ Preuzmi PDF** → otvori fajl i proveri sadržaj (sa svim slovima č, ć, đ, š, ž).

---

## J. Etapa 7 – Docker, više računara i odbrana

### J.0 Ubacivanje etape 7
1. Ugasi Engine i Client (Ctrl + C).
2. Iz foldera `DRS_TIM18`:
   ```
   tar -xf "%USERPROFILE%\Downloads\DRS_TIM18_etapa1-7.zip" -C "%USERPROFILE%\Desktop"
   ```
3. U folderu `engine`: `py -3.9 -m pipenv install` (dodati su `pillow` i `gunicorn`; gunicorn se koristi samo u Docker-u).

### J.1 Ceo sistem u Docker-u (jedan računar)
Sve komponente rade u kontejnerima: **mysql, redis, mailpit, engine (gunicorn, 2 procesa), weather-worker (zaseban proces), client (nginx)**.

1. Ugasi lokalni Engine i Client (port 5000 mora biti slobodan).
2. Iz foldera `DRS_TIM18`:
   ```
   docker compose up -d --build
   ```
   Prvi build traje nekoliko minuta (preuzima Python, Node i nginx image-e).
3. Provera:
   ```
   docker compose ps
   ```
   Treba da rade: `drs_mysql`, `drs_redis`, `drs_mailpit`, `drs_engine` (healthy), `drs_weather_worker`, `drs_client`.
4. Aplikacija: **http://localhost:8080** (sada port 8080, a ne 5173). Mejlovi: http://localhost:8025.
   Baza je ista kao do sada, pa su tvoji korisnici i staze i dalje tu.
5. Logovi:
   ```
   docker compose logs -f engine
   docker compose logs -f weather-worker
   ```
6. Gašenje: `docker compose down` (podaci ostaju).

Kako to radi: nginx u `client` kontejneru servira React aplikaciju i prosleđuje `/api` i `/ws` Engine-u, pa klijent i server rade na istoj adresi (nema CORS problema, a isti build radi na bilo kojoj IP adresi).

### J.2 Test podaci za odbranu
Jednom (sistem mora da radi):
- u Docker-u: `docker compose exec engine python seed_demo.py`
- ili lokalno, u folderu `engine`: `py -3.9 -m pipenv run python seed_demo.py`

Upisuje 7 korisnika (lozinka za sve: `Planina1`), 8 staza na pravim vrhovima (Midžor, Pančićev vrh, Banjska stena, Šiljak na Rtnju, Trem, Tornik, Jankov kamen, Crveni čot) sa slikama, 21 ocenu, 15 prelazaka, komentare, omiljene i praćenja.

| Uloga | Email |
|---|---|
| Administrator | `admin@planinari.rs` / `Admin1234` |
| Autori | `milan@demo.rs`, `jelena@demo.rs`, `stefan@demo.rs` |
| Planinari | `marija@demo.rs`, `nikola@demo.rs`, `ivana@demo.rs` |
| Planinar sa zahtevom za autora | `luka@demo.rs` |

Skripta se može pokrenuti više puta – ako podaci već postoje, ne radi ništa.

### J.3 Pokretanje na više računara
Računari moraju biti u **istoj mreži** (isti Wi-Fi ili hotspot). IP adresu računara vidiš komandom `ipconfig` (red **IPv4 Address**, npr. `192.168.1.10`).

**Najjednostavnije – 2 računara:**
- Računar 1 pokreće ceo sistem: `docker compose up -d --build`
- Na računaru 2 se samo otvori browser: `http://<IP računara 1>:8080`

**Komponente na različitim računarima (A, B, C):**

| Računar | Šta radi | Komanda (iz foldera `DRS_TIM18`) |
|---|---|---|
| A | MySQL, Redis, Mailpit | `docker compose -f docker-compose.dev.yml up -d` |
| B | Engine + worker | `docker compose --env-file vise-racunara.env -f docker-compose.engine.yml up -d --build` |
| C | Client (nginx) | `docker compose --env-file vise-racunara.env -f docker-compose.client.yml up -d --build` |

Na računarima B i C napravi fajl `vise-racunara.env` (kopija `vise-racunara.env.example`) i upiši IP adrese:
```
DATA_HOST=192.168.1.10     (računar A)
ENGINE_HOST=192.168.1.11   (računar B)
CLIENT_HOST=192.168.1.12   (računar C)
```
Aplikacija se otvara na: `http://<IP računara C>:8080`.
Ako imate samo 2 računara, jedan može biti i A i B (pokrene oba fajla).

**Windows firewall** mora da propusti portove: 3307, 6379, 1025 (računar A), 5000 (B), 8080 (C).
U PowerShell-u **kao administrator**:
```
New-NetFirewallRule -DisplayName "DRS projekat" -Direction Inbound -Protocol TCP -LocalPort 3307,6379,1025,8025,5000,8080 -Action Allow
```

### J.4 Spisak za odbranu
1. `docker compose up -d --build` → `docker compose ps` (6 kontejnera)
2. `docker compose exec engine python seed_demo.py`
3. Otvoriti http://localhost:8080 (i sa drugog računara preko IP adrese)
4. Prijava/registracija, blokada posle 3 pokušaja (deo D), odjava
5. Admin: Luka → odobri zahtev uživo, mejl u Mailpit-u (deo E)
6. Staza: ocena, omiljene, komentar → mejl autoru, keš popularnih (deo F)
7. Praćenje + novi prelazak → obaveštenje uživo, rekord, profil autora (deo G)
8. Uslovi na vrhu, circuit breaker, upozorenje o nevremenu (deo H)
9. PDF izveštaj (deo I)
10. Pokazati procese: `docker compose logs engine | findstr pid` (mejl, PDF) i `docker compose logs weather-worker`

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
| `docker compose up` javlja da je port 5000 zauzet | ugasi lokalno pokrenut Engine (Ctrl + C) |
| `drs_engine` nije healthy | `docker compose logs engine` – najčešće još čeka bazu; sačekaj minut |
| Sa drugog računara se ne otvara stranica | firewall (J.3), ili računari nisu u istoj mreži; probaj `ping <IP>` |
