<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo.svg">
    <img src="assets/logo-light.svg" alt="donga?" width="360">
  </picture>
</p>

> *«Donga du?»* – skiløperslang for å gå på en smell.

**donga?** viser deg nøyaktig *hvor* du tapte tid i et renn eller en intervalløkt.
Last opp GPX-filer (fra Strava, Garmin osv.), så finner appen rundene, deler løypa i
**motbakker, utforkjøringer og flatt**, og tegner tidsdifferansen mot en null-linje – runde for
runde og løper for løper.

*English: donga? is a cross-country ski pacing analyser. Upload GPX files, it finds the laps,
splits the course into uphill/downhill/flat and plots the time gap to a reference lap.*

---

## Innhold

1. [Hva du trenger](#1-hva-du-trenger)
2. [Installere og starte](#2-installere-og-starte)
3. [Skaffe GPX-filer](#3-skaffe-gpx-filer)
4. [Slik bruker du appen](#4-slik-bruker-du-appen)
5. [Tips og feilsøking](#5-tips-og-feilsøking)
6. [For viderekomne](#6-for-viderekomne)

---

## 1. Hva du trenger

| | |
|---|---|
| **Datamaskin** | Mac, Windows eller Linux |
| **Python 3.10 eller nyere** | Gratis fra [python.org/downloads](https://www.python.org/downloads/) |
| **GPX-filer** | Fra din egen klokke / Strava, og gjerne fra andre som gikk samme løype |
| **Nettleser** | Appen åpnes i nettleseren, men alt kjører lokalt på din maskin |

> **Har jeg Python?** Åpne Terminal (Mac) eller Ledetekst (Windows) og skriv `python3 --version`
> (Windows: `py --version`). Står det `Python 3.10` eller høyere, er du klar.
> Hvis ikke: last ned fra python.org. **Windows:** huk av for *«Add python.exe to PATH»* under installasjonen.

---

## 2. Installere og starte

### Steg 1 – Last ned donga?

**Enklest:** trykk den grønne **Code**-knappen øverst på GitHub-siden → **Download ZIP**,
og pakk ut mappen et sted du finner den igjen (f.eks. Dokumenter).

*Har du git:* `git clone https://github.com/EdvardSandvik/donga.git`

### Steg 2 – Start appen

| Mac | Windows |
|---|---|
| Dobbeltklikk **`start.command`** i mappen. | Dobbeltklikk **`start.bat`** i mappen. |
| Første gang kan macOS si at filen er fra en «ukjent utvikler»: høyreklikk → **Åpne** → **Åpne**. | Første gang kan Windows vise «Windows beskyttet PC-en»: trykk **Mer info** → **Kjør likevel**. |

**Første gang** installeres alt automatisk (1–3 minutter). Deretter åpnes appen i nettleseren
på **http://localhost:8501**. Neste gang starter den med en gang.

**Stoppe appen:** lukk terminalvinduet som åpnet seg.

<details>
<summary>Foretrekker du å skrive kommandoene selv?</summary>

```bash
cd donga
python3 -m venv .venv                       # Windows: py -m venv .venv
.venv/bin/pip install -r requirements.txt   # Windows: .venv\Scripts\pip install -r requirements.txt
.venv/bin/streamlit run app.py              # Windows: .venv\Scripts\streamlit run app.py
```
</details>

---

## 3. Skaffe GPX-filer

**Fra din egen Strava-aktivitet:** åpne aktiviteten på strava.com (på PC) → klikk **⋯** (tre prikker)
til venstre → **Eksporter GPX**.

**Fra Garmin Connect:** åpne aktiviteten → tannhjulet øverst til høyre → **Eksporter til GPX**.

**Fra andre løpere:** be dem eksportere sin egen GPX og sende den til deg (Strava lar deg bare
eksportere dine egne aktiviteter med tider). Del gjerne en felles mappe i klubben.

> 💡 Filene må ha **tid** i seg. «Rute»-filer uten tid (f.eks. løypekart) kan ikke brukes til tidsanalyse.

---

## 4. Slik bruker du appen

### Kort fortalt

1. **Last opp** GPX-filene i menyen til venstre (dra og slipp, flere om gangen).
2. Appen **finner rundene og segmentene selv**.
3. Se på **Tidsdifferanse** for å finne ut hvor du taper tid.

> Den **første filen** du laster opp bestemmer løypa og hvor runden starter.
> Legg derfor helst inn din egen (eller den beste) filen først.

### Menyen til venstre

| Del | Hva den gjør |
|---|---|
| **Mørk modus** | Bytt mellom mørkt og lyst tema. |
| **filer** | Last opp GPX-filer. |
| **utøvere** | Gi løperne korte navn (f.eks. «Edvard»). **↓** laster ned GPX-en, **x** fjerner den. |
| **rundedefinisjon** | Rundelengde, hvor runden starter, og maks antall runder. Står på *auto* – endre bare hvis rundene blir feil (se [Tips](#5-tips-og-feilsøking)). |
| **segmenter** | Hvor bratt det må være før det regnes som motbakke/utfor, og korteste segment. |

### Fanene

#### 📉 Tidsdifferanse – *hvor tapte jeg tid?*

Hovedgrafen. Hver linje er en løper eller en runde, målt mot **null-linjen** (den du sammenligner med).

- **Linjen går nedover** = du taper tid der. **Oppover** = du tar inn tid.
- Bakgrunnsfargen viser terrenget: **rød = motbakke**, **grønn = utfor**, **grå = flatt**.
  Høydeprofilen ligger under grafen.
- **Visning:**
  - **Hele løpet** – alle runder etter hverandre (streker = rundeskifte).
  - **Per runde** – rundene oppå hverandre, så du kan sammenligne samme bakke runde for runde.
- **Velg hva som vises:** huk av runder/løpere. Klikk et **navn** for alle rundene til den løperen,
  eller **Runde N** for den runden for alle. **Alle / Ingen / Beste** er snarveier.
- **Null-linje:** velg hvem/hvilken runde du vil sammenligne mot (standard: den raskeste).
- **Uthev:** gjør én løper tykkere i grafen.
- Tabellen under viser **tid tapt totalt, i motbakker, utfor og på flatt**.

#### 🟩 Segmenter – *hvilke bakker er jeg god/svak i?*

Hver kolonne er ett parti av løypa, med et lite kart og en liten høydeprofil som viser hvor partiet
er. Cellene viser tid bak den beste på partiet.

- **Grønn = best, rød = svakest** i hver kolonne. *(#2, #1)* = plassering på runde 1 og 2.
- **Partier:** vis bare utfor, motbakker eller flatt.
- **Rader:** *Utøvere* (summert over rundene) eller *Runder* (hver runde for seg – fint for intervaller).
- `*` betyr at løperen mangler data for noen runder/partier (f.eks. klokka stoppet før mål).
  Disse delene tas ikke med i totalen, så sammenligningen blir rettferdig.
- **Rediger segmenter:** segmentene foreslås automatisk, men du kan endre dem i tabellen:
  endre **Start (m)** eller **Type**, legg til en rad for å dele et segment, slett en rad for å slå
  sammen. Trykk **Bruk endringer**. **Automatisk** tilbakestiller.

#### ⏱ Rundetider

Søylediagram og tabell med alle rundetidene. `*` = runden er ikke fullført (opptaket stoppet før streken).

#### ✂️ Beskjæring – *fjern oppvarming og nedjogg*

Viser farten gjennom hele filen, så det er lett å se oppvarming, start og stopp.

- Dra **start – slutt** for å fjerne det som ikke er en del av løpet.
- **Fjern stillstand i start/slutt** (på som standard) fjerner tiden du står stille på startstreken
  og etter målgang. Den skraverte delen er det som fjernes.
- Teksten viser hvor mange runder som ble funnet i hver fil.

#### 🗺 Løype

Høydeprofil og kart farget etter terreng, og en liste over alle segmentene. Her kan du også velge
hvilken runde som definerer løypa.

---

## 5. Tips og feilsøking

| Problem | Løsning |
|---|---|
| **Bare én runde blir funnet** | Sjekk **Beskjæring** – fjern oppvarming/nedjogg. Prøv også å skrive inn **Rundelengde** manuelt. |
| **Startstreken er et annet sted enn rundepasseringen** | Huk av **Runde 1 starter ved løpsstart**. |
| **Rundene starter feil sted** | Sett **Rundepassering** til antall meter inn i første fil der runden skal starte (‑1 = automatisk). |
| **⚠-meldinger øverst** | Appen forteller hva den har gjort, f.eks. at en rundepassering ikke ble funnet (GPS-bortfall). Rundene beholder riktig nummer. |
| **Rare bakker / for mange segmenter** | Øk **Min. segmentlengde** eller **Stigningsgrense**, eller rediger segmentene i **Segmenter**-fanen. |
| **Høydene ser forskjellige ut mellom klokker** | Normalt – klokker måler høyde ulikt. Løypa tegnes fra én løper (velg i **Løype**). |
| **Appen starter ikke** | Sjekk at Python er 3.10 eller nyere. Slett mappen `.venv` og start på nytt. |
| **Port 8501 er opptatt** | Appen kjører allerede i et annet vindu – bruk det, eller lukk det. |

**Hvor nøyaktig er det?** GPS har noen meters unøyaktighet. Små forskjeller (under ~1 sekund på et
kort parti) bør du ikke legge for mye i. Store, gjentatte tap i samme bakke er det som er interessant.

---

## 6. For viderekomne

### Start med filer ferdig lastet inn

```bash
./start.command ~/Downloads/renn/*.gpx      # Mac/Linux
start.bat C:\renn\a.gpx C:\renn\b.gpx       # Windows
```

### Kommandolinje (lager PNG-bilder og CSV-filer)

```bash
.venv/bin/python -m donga edvard.gpx david.gpx --names Edvard David --out output/renn
```

Valg: `--ref NAVN:RUNDE` (null-linje), `--loop METER` (rundelengde), `--sf LAT,LON`
(rundepassering), `--highlight NAVN` (tykkere linje), `--keep-standing` (ikke fjern stillstand).

### Hente fra Strava-lenker (kun lokalt, på eget ansvar)

Under **strava-lenker** i menyen kan du lime inn lenker til Strava-aktiviteter som *din* konto
kan se. Appen bruker din egen innlogging (informasjonskapselen `_strava4_session`, finnes i Chrome
under Utviklerverktøy → Application → Cookies → strava.com). Du kan også sette den som
miljøvariabelen `STRAVA_SESSION` før du starter appen.

- Kjør **bare lokalt** på din egen maskin. Informasjonskapselen er som et passord – del den aldri.
- Dette er ikke et offisielt Strava-API og kan slutte å virke. Bruk det bare til personlig analyse,
  og respekter andres personverninnstillinger og [Stravas vilkår](https://www.strava.com/legal/terms).

### Hva skjer under panseret?

1. **Runder:** finner rundelengden ved å se hvor sporet går over seg selv, og teller passeringer
   av rundestreken.
2. **Justering:** hver runde projiseres på en referanserunde, så alle sammenlignes på samme sted i
   løypa – selv om GPS-en måler litt ulik distanse.
3. **Segmenter:** høydeprofilen glattes og deles i motbakke / utfor / flatt etter stigning.
4. **Tidsdifferanse:** tid ved hver meter minus null-linjens tid ved samme meter.

Koden ligger i `donga/` (analyse) og `app.py` (appen).

### Personvern

Alt kjører lokalt. GPX-filer lastes ikke opp noe sted, og `*.gpx` er utelatt fra git.
