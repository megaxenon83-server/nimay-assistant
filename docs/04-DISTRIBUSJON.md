# Distribusjon: Windows-installatør, QR-paring og Tailscale

**Dato:** 29. november 2026
**Kort svar:** Ja – alle tre delene er gjennomførbare, og to av dem er allerede bygget og testet. Selve installatøren er skrevet, men ikke kompilert ennå.

---

## 1. Hva som faktisk virker nå

| Del | Status | Bevis |
|---|---|---|
| QR-paring, API | **Bygget og testet** | Kode generert, QR dekodet med OpenCV og innholdet stemte |
| Engangskode | **Testet** | Første claim gir token; andre forsøk avvises med 400 |
| Tailscale-tilgang | **Testet** | `http://100.110.243.76:8088/api/health` → 200 fra samme maskin over Tailscale-IP |
| QR ved oppstart | **Testet** | Tjeneren skriver `voices/pair.png`, åpner bildet og skriver koden i konsollet |
| Windows-installatør | **Skrevet, ikke kompilert** | `installer/nimay.iss` + `build-installer.ps1` |
| Oppsettsveiviser | **Skrevet, ikke kjørt ende-til-ende** | `installer/setup-nimay.ps1` |

Eksempel fra en faktisk oppstart:

```
  ==============================================
   PARINGSKODE: CKNJTG3ZJ2
   gyldig i 5 minutter
   QR-bilde:    C:\Prosjekter\nimay-assistant\voices\pair.png
   LAN:         192.168.50.159
   Tailscale:   100.110.243.76
   MagicDNS:    rtx4080.tail6a2f1e.ts.net
  ==============================================
```

---

## 2. Hvordan paringen fungerer

```
Tjeneren                          Telefonen
   │                                  │
   │  POST /api/pair/start (admin)    │
   │  → engangskode (10 tegn, 5 min)  │
   │  → QR med LAN + Tailscale + port │
   │                                  │
   │  ◄──── skanner QR ───────────────┤
   │                                  │
   │  POST /api/pair/claim {kode}     │
   │  → ny konto «enhet_moto_g86»     │
   │  → langtids-token (400 dager)    │
   │                                  │
   │  ◄──── Bearer-token ─────────────┤
```

**Hvorfor engangskode og ikke PIN i QR-en:** en QR-kode blir ofte stående på en skjerm, og kan fotograferes av hvem som helst i rommet. Engangskoden er verdiløs etter ett bruk og utløper etter fem minutter. Selve tokenet finnes ikke i QR-koden – det utstedes først når telefonen har bevist at den har koden.

**Hvorfor hver enhet får egen konto:** da kan en mistet telefon tilbakekalles uten at resten av familien må pare på nytt.

---

## 3. Windows-installatøren

### Design

Installasjonen er **liten (noen MB)**, fordi modellene ikke følger med:

| Steg | Hva som skjer | Størrelse |
|---|---|---|
| 1. Installer | Koden legges i `C:\Program Files\Nimay` | ~2 MB |
| 2. «Sett opp Nimay» | Lager Python-miljø og installerer PyTorch + avhengigheter | ~3 GB nedlasting |
| 3. Samme veiviser | Laster ned VoxCPM2 | ~9,5 GB |
| 4. «Nimay Server» | Starter tjeneren, laster modellen (15–20 s), viser QR | – |

Det er samme mønster som Ollama bruker: liten installatør, modellene lastes ned ved første kjøring med framdrift.

### Hva installatøren gjør

- Sjekker GPU og RAM før den gjør noe (`setup-nimay.ps1`).
- Legger inn Start-menyvalg: **Nimay Server**, **Sett opp Nimay**, **Avinstaller**.
- Valgfritt: åpner port 8088 i brannmuren for private nettverk (kreves for at telefonen skal finne tjeneren).
- Valgfritt: autostart ved innlogging.
- Avinstallering fjerner `envs/`, `models/` og `voices/` – altså også samtaler og stemmeprofiler. Det bør den kanskje spørre om først.

### Bygge den

```powershell
winget install -e --id JRSoftware.InnoSetup   # eller last ned fra jrsoftware.org
installer\build-installer.ps1                  # → dist\Nimay-Server-0.5.0-setup.exe
```

**Ikke gjort:** installatøren er ikke kompilert her (Inno Setup manglet på maskinen), ikke kode-signert, og oppsettsveiviseren er ikke kjørt fra en ren Windows-installasjon. Tre ting må verifiseres før den kan gis til andre:

1. At `setup-nimay.ps1` fungerer på en maskin uten Python og uten CUDA-driver.
2. At installatøren ikke krever admin-rettigheter for selve kjøringen (bare for brannmur).
3. At avinstallering ikke sletter familiens stemmeprofiler uten advarsel.

---

## 4. Tailscale – «på farten»

To modeller, og de passer ulike familier:

**A. Alle enheter i samme tailnet (enklest).** Familien inviteres til tailnettet ditt, telefonen får 100.x-adresse, og appen bruker Tailscale-IP-en eller MagicDNS-navnet (`rtx4080.tail6a2f1e.ts.net`). Virker overalt, uten portåpning. Ulempen er at alle medlemmer må ha Tailscale installert og innlogget.

**B. Bare tjeneren i tailnet, telefonen på vanlig nett (bedre for barn).** Da må tjeneren eksponeres trygt. Tailscale har `tailscale serve` som gir HTTPS med gyldig sertifikat på et `*.ts.net`-navn, uten å åpne porter i ruteren:

```powershell
tailscale serve --bg 8088
# → https://rtx4080.tail6a2f1e.ts.net/
```

Det gir kryptering (som mangler i dag, se §6) og et stabilt navn som fungerer både hjemme og ute.

**Anbefaling:** B for familien, A for deg som administrator. Uansett må appen kunne velge mellom flere adresser – QR-en inneholder allerede både LAN og Tailscale, så appen kan prøve LAN først og falle tilbake til Tailscale.

---

## 5. Android-siden

Appen har i dag innlogging med PIN. For QR-paring må disse delene til:

| Del | Arbeid |
|---|---|
| Kameraskanning | CameraX + ML Kit Barcode (eller ZXing for å unngå Google-avhengighet) |
| Dyp lenke | `nimay://pair?...` – appen må registrere intent-filter |
| Token-lagring | `EncryptedSharedPreferences` eller Keystore |
| Valg av adresse | Prøv LAN, fall tilbake til Tailscale, vis hvilken som brukes |
| Manuell kode | Skriv inn de 10 tegnene hvis kameraet ikke virker |
| Tilbakekalling | «Glem denne enheten» sletter token lokalt og kontoen på tjeneren |

Dette er et par dagers arbeid, ikke uker. API-et er klart og testet.

---

## 6. Sikkerhet – hva som er bra og hva som mangler

**Bra:**
- Engangskode, konstant-tids sammenligning, 5-minutters utløp.
- Eget token per enhet, 400 dagers levetid, kan tilbakekalles.
- PIN lagres med salt og SHA-256; token lagres som SHA-256.
- Isolasjon per familiemedlem er testet (barn får 403 på foreldres stemmer).

**Mangler:**
- **Ingen TLS.** Tjeneren snakker HTTP. På hjemmenettet er det akseptabelt, men over internett er det ikke. `tailscale serve` løser det.
- **Firesifret PIN** er svakt hvis tjeneren eksponeres. For en lokal tjeneste er det forholdsmessig, men ved ekstern tilgang bør det være lengre.
- **Ingen rate limiting** på `/api/login`. Bør legges inn før noe eksponeres.
- **Ingen tilbakekalling i UI** – må gjøres via API eller ved å slette `voices/auth.json` (som logger ut alle).

---

## 7. Lisens og distribusjon

Dette henger sammen med GitHub-spørsmålet:

- **VoxCPM2 (Apache-2.0)** kan distribueres, også som nedlasting fra installatøren. Behold NOTICE og merk eventuelle endringer.
- **Ikke pakk Gemma.** Gemma er ikke åpen kildekode. Installatøren bør ikke installere eller anbefale en bestemt LLM som standard før det er avklart.
- **Ikke pakk Higgs TTS 3** – non-commercial.
- **Merk AI-generert tale** i appen og i prøvene (EU AI Act art. 50 og VoxCPM2s egen modellkort).
- **Ingen ekte personstemmer** i distribusjonen uten samtykke.

---

## 8. Gjenstår før dette kan gis til noen utenfor huset

| Punkt | Alvor |
|---|---|
| Kompilere og teste installatøren på ren Windows | **Høy** |
| TLS via `tailscale serve` eller lokal sertifikatutstedelse | **Høy** |
| Rate limiting på innlogging | Middels |
| QR-skanner i Android-appen | Middels |
| Kode-signering (ellers SmartScreen-advarsel) | Middels |
| Auto-oppdatering av kode og modeller | Lav |
| Avinstallering som spør om stemmeprofiler skal beholdes | Lav |

---

## 9. Tjeneren kjorer pa B580 (oppdatert 29.11.2026)

Voice Studio kjorer na pa `DESKTOP-O016JMG` – **192.168.50.3:8088** – med VoxCPM2 pa Intel Arc via PyTorch XPU. RTX 4080-maskinen brukes bare til utvikling.

| Detalj | Verdi |
|---|---|
| Adresse (LAN) | `http://192.168.50.3:8088` |
| Tailscale | `http://100.105.157.25:8088` (node `desktop-o016jmg`) |
| Kaldstart | **90–96 s** (XPU laster 6,5 GB modell + oppvarming) |
| Varm responstid | ~1,4 s per setning |
| Oppstart | **Ekte Windows-tjeneste** `NimayServer` (NSSM), autostart ved boot, automatisk gjenoppstart ved krasj |
| Kode | `F:\nimay\app` (oppdateres automatisk fra GitHub hvert 30. min) |

### To fallgruver som kostet tid

1. **Brannmuren.** Porten lyttet lokalt, men svarte ikke pa LAN. Løsningen var en regel for privat/domene-profil:
   ```powershell
   netsh advfirewall firewall add rule name="Nimay Server (8088)" dir=in action=allow protocol=TCP localport=8088 profile=private
   ```
   Uten denne virker alt lokalt og ingenting fra telefonen.

2. **To tjenere pa samme GPU.** En gammel instans holdt 5,9 GB, den nye trengte 6,5 GB, og resultatet var `UR_RESULT_ERROR_OUT_OF_RESOURCES` – en feilmelding som ikke sier hva som er galt. Tjeneren sjekker na porten for den laster modellen og sier tydelig fra (`v0.3.1`).

### Restart og paring

```powershell
# restart (laster modellen pa nytt, ca. 90 s)
schtasks /End /TN "Nimay Server"; schtasks /Run /TN "Nimay Server"

# ny paringskode mot B580
tools\pair-now.ps1 -Pin <eier-PIN> -Base http://192.168.50.3:8088
```

### Windows-tjenesten (v0.4.0)

Tjeneren kjorer som ekte tjeneste, ikke oppstartsoppgave:

| | |
|---|---|
| Navn | `NimayServer` |
| Installert med | NSSM 2.24 (`F:\nimay\tools\nssm.exe`) |
| Oppstart | `SERVICE_AUTO_START` – starter for innlogging |
| Krasj | `AppExit Default Restart` + 5 s forsinkelse |
| Logger | `F:\nimay\app\server.out.log` (roteres ved 10 MB) |

```powershell
sc.exe query NimayServer      # status
sc.exe stop NimayServer
sc.exe start NimayServer
```

**Merk:** pywin32-tjenesten ble forsokt forst og feilet med feil 1053 (venv-ens `pythonservice.exe` far ikke kontakt med SCM). NSSM loser samme oppgave uten Python-spesifikke avhengigheter.
