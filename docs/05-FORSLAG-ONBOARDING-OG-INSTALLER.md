# Forslag: onboarding, demo-modus og ekte Windows-installer

**Dato:** 29. november 2026
**Status:** Forslag. Ingenting er bygget ennå – dette er grunnlaget for gjennomgangen.

---

## 0. Det som gikk galt i dag (kort)

Tjeneren på B580 krasjet med `UR_RESULT_ERROR_OUT_OF_RESOURCES`. Årsaken var **to samtidige Nimay-tjenere** på samme GPU: en gammel instans fra et tidligere startforsøk holdt 5,9 GB, og den nye trengte 6,4 GB. 12 GB holdt ikke til begge.

Rettet: gjenglemte prosesser er stoppet, VRAM er nede på 495 MB, og tjeneren starter på nytt. **Lærdom:** oppstartsskriptet må sjekke om porten/GPU-en allerede er i bruk før det laster modellen, og si det tydelig i stedet for å krasje med en Level Zero-feil ingen forstår.

---

## 1. Onboarding i Android-appen

### Målet

En person som aldri har hørt om Nimay skal kunne åpne appen og være i gang på under to minutter, uten å lese dokumentasjon. Underveis skal appen forklare *hvorfor* den spør om det den spør om.

### Flyt (syv steg, kan hoppes over)

| # | Skjerm | Tekst (utkast) | Hva som skjer |
|---|---|---|---|
| 1 | **Hei** | «Hei! Jeg er Nimay – din egen assistent. Jeg kjører lokalt på maskinen din, ikke i skyen. Ingenting du sier forlater hjemmet ditt.» | Ingen valg. Én knapp: «Fortsett». |
| 2 | **Hvor er hjernen?** | «Jeg trenger en datamaskin å bo på. Har du allerede satt opp Nimay Server på en PC?» | To valg: «Ja, jeg har en server» / «Nei, vis meg hvordan» (lenke til kort veiledning + Tailscale-anbefaling) |
| 3 | **Pare** | «Åpne Nimay Server på PC-en. Der vises en QR-kode. Skann den her.» | Kamera åpnes direkte. Manuell kode som fallback. |
| 4 | **Test** | «Ser du dette? Da virker det.» + grønn hake + navnet på tjeneren | Appen kaller `/api/health` og viser faktisk status |
| 5 | **Tailscale** (anbefaling, ikke krav) | «Vil du bruke meg når du ikke er hjemme? Da anbefaler jeg Tailscale – det er gratis og kryptert. Jeg kan hjelpe deg i gang.» | «Ja, vis meg» → tre skjermbilder med steg · «Hopp over» |
| 6 | **Stemme** | «Hvilken stemme vil du at jeg skal ha?» + tre forhåndslyttinger (varm kvinne, rolig mann, leken) | Velg én. Kan endres senere. |
| 7 | **Ferdig** | «Da er jeg klar. Du kan snakke med meg, skrive til meg, eller be meg huske ting. Vil du vite mer?» | «Vis meg tre ting jeg kan si» / «Hopp over» |

### Prinsipper

- **Aldri en vegg av tekst.** Maks to setninger per skjerm.
- **Alltid en vei ut.** «Hopp over» er synlig fra steg 2.
- **Ingen falske fremskritt.** Steg 4 viser ekte svar fra tjeneren eller en ekte feil.
- **Tailscale er en anbefaling, ikke et krav.** Appen skal fungere helt fint uten.
- **Onboarding kan kjøres på nytt** fra Innstillinger → «Vis introduksjonen igjen».

### Teknisk

- `OnboardingScreen.kt` med `HorizontalPager` og syv sider, eller egen nav-graf.
- Fullført-flagg i `AppSettings` (`onboarding_done`).
- Tailscale-steget er ren veiledning (tekst + bilder) – appen kan ikke installere Tailscale for brukeren, men kan lenke til Play Store og vise hvordan man logger inn.
- Paring (steg 3) gjenbruker QR-skanneren som allerede finnes.

---

## 2. Demo-modus og «Nullstill»-knapp

### Problemet i dag

Appen viser «Familien Hansen», fire familiemedlemmer, avtaler med navn og en handleliste. Det er *eksempeldata som ligger i UI-koden*, ikke i databasen. Det ser ekte ut, men er det ikke – og det finnes ingen måte å fjerne det på.

### Forslag

**A. Demo-modus som en eksplisitt tilstand.**

- En egen `DemoBanner` øverst: «Demo-data – dette er ikke din familie» med knappen **«Fjern demo»**.
- Når demo fjernes: alle eksempelnavn, avtaler, handleliste og samtaler slettes fra UI-laget, og appen viser en tom, ekte tilstand: «Ingen avtaler i dag», «Handlelisten er tom».
- Demo-data skal **aldri** ligge i backend eller i databasen – bare i en `DemoContent`-fil som byttes ut med ekte data når tjeneren svarer.

**B. Nullstill-knapp i Innstillinger → Personvern.**

- «Slett alle data på denne telefonen» → bekreftelse med skriving av ordet SLETT.
- «Nullstill til demotilstand» (for utvikling og demonstrasjon).
- Sletter: lokale preferanser, token, valgt stemme, samtalelokalt. Spør om den også skal slette profilen på tjeneren.

**C. Førstegangsopplevelse uten demo.**

Demo bør være **på** bare i debug-bygg og i en eksplisitt «vis demo»-modus, aldri i en vanlig release. En ny bruker skal møte tomme, ærlige tilstander – ikke en oppdiktet familie.

### Hvorfor det er viktig

En assistent som påstår at du har en avtale kl. 08:30 med «Tannlege Vika» når du ikke har det, undergraver den tilliten hele produktet hviler på. Tomme tilstander med en tydelig «legg til»-handling er ærligere og faktisk mer innbydende.

---

## 3. Ekte Windows-installer

### Dagens situasjon

Det finnes en `.zip` med et PowerShell-skript. Det er ikke en installer. Brukeren må pakke ut, finne riktig fil, kjøre et skript som Windows blokkerer, og forstå hva som skjer.

### Forslag: Inno Setup med hardware-sjekk

**Fil:** `Nimay-Setup-0.4.0.exe`, ca. 8–12 MB, signert.

#### Side 1 – Velkommen
Kort: «Nimay er din egen assistent. Den kjører på denne PC-en og snakker med telefonen din. Ingenting sendes til skyen.»

#### Side 2 – Maskinvare (automatisk, dette er nøkkelen)
Installereren sjekker og viser en **dom** i klartekst, ikke bare tall:

| Sjekk | Eksempel | Dom |
|---|---|---|
| GPU med ≥ 8 GB VRAM (Arc/NVIDIA/AMD) | «Intel Arc B580, 12 GB» | ✅ «Klar for lokal assistent» |
| GPU med 4–8 GB | «NVIDIA GTX 1660, 6 GB» | ⚠️ «Fungerer, men tregere. Vurder en nyere GPU.» |
| Ingen dedikert GPU | «Intel UHD 770» | ❌ «Denne PC-en er ikke rask nok for talemodellen. Du kan fortsatt bruke Nimay som tekstassistent.» |
| RAM ≥ 16 GB | «47,8 GB» | ✅ |
| RAM < 16 GB | «8 GB» | ⚠️ «Lite minne. Lukk andre programmer.» |
| Ledig disk ≥ 25 GB | «728 GB» | ✅ |
| Windows 11 / 10 64-bit | | ✅ |

**Konklusjon øverst:** «✅ Denne PC-en er klar for lokal assistent» eller «⚠️ Denne PC-en kan kjøre Nimay, men tregere enn anbefalt» – med en «Hva betyr dette?»-lenke, ikke en vegg av tekst.

Hvis maskinen ikke er kvalifisert: tilby **tekstmodus** (uten TTS) eller avbryt pent.

#### Side 3 – Plassering og valg
- Mappe (standard `C:\Program Files\Nimay`)
- Avkrysning: «Start Nimay automatisk når jeg logger inn» (standard på)
- Avkrysning: «Åpne port 8088 i brannmuren for private nettverk» (standard på)
- Avkrysning: «Installer Tailscale for tilgang utenfra» (lenke, ikke automatisk)

#### Side 4 – Nedlasting (med ekte framdrift)
- «Laster ned PyTorch (2,8 GB) … 43 %»
- «Laster ned VoxCPM2-stemmen (9,5 GB) … 12 %»
- Vis **faktisk** hastighet og gjenstående tid, ikke en animasjon.
- Mulighet for å avbryte og gjenoppta senere.

#### Side 5 – Ferdig
- «Nimay kjører nå. Åpne appen på telefonen og skann koden.»
- QR-koden vises **i installerens sluttside**, ikke i et svart konsollvindu.
- To knapper: «Åpne Nimay-mappen» og «Lukk».

#### Avinstallering
- Spør: «Vil du beholde stemmeprofilene og samtalene dine?» (standard: ja, de ligger i `%APPDATA%`)
- Fjerner brannmurregel, oppstartsoppgave og tjeneste.

### Teknisk gjennomføring

| Del | Løsning |
|---|---|
| Installer-rammeverk | Inno Setup 6 (allerede skrevet skript, må kompileres) |
| Hardware-sjekk | PowerShell-script innebygd i installeren (`[Code]`-seksjon eller ekstern `.ps1` som kalles med `-WindowStyle Hidden` og returnerer JSON) |
| Nedlasting | Egen `nimay-setup.exe --download` som kjører etter installasjon, med eget framdriftsvindu (WinForms i PowerShell, eller en liten Python-GUI) |
| Tjeneste | Oppstartsoppgave (som i dag) eller ekte Windows-tjeneste via `sc create` |
| Signering | `signtool` med kode-signeringssertifikat (~1 500–3 000 kr/år). Uten det får brukeren SmartScreen-advarsel. |
| Oppdatering | Installer sjekker GitHub-releases ved oppstart og tilbyr oppdatering |

### Alternativ hvis Inno Setup er for tungt

**MSIX** (Windows App Installer) gir en moderne installasjonsopplevelse og oppdatering via App Installer, men krever pakking og signering, og har strengere sandkassekrav. Anbefales ikke for en tjeneste som skal lytte på en port.

---

## 4. Prioritert rekkefølge

| # | Tiltak | Hvorfor først |
|---|---|---|
| 1 | **Demo-modus + nullstilling** | Rettet en tillitsfeil: appen påstår ting som ikke er sanne |
| 2 | **Onboarding** | Førsteinntrykket; uten den er appen en samling skjermer |
| 3 | **Ekte installer med hardware-dom** | Uten den kan ingen andre enn deg installere |
| 4 | **Tailscale-hjelp** | Gjør «på farten» mulig uten manuell oppsett |
| 5 | **Kode-signering** | Fjerner skummel advarsel |
| 6 | **Auto-oppdatering i installeren** | Lukker sirkelen med release-regelen |

---

## 5. Åpne spørsmål til gjennomgangen

1. **Demo:** skal demo være synlig som standard i release, eller bare bak en innstilling? (Jeg anbefaler: bare bak «Vis demo».)
2. **Onboarding:** syv steg kan være for mange. Er fire nok (hei → pare → test → ferdig)?
3. **Installer:** skal den tilby tekstmodus på svake maskiner, eller avbryte?
4. **Tailscale:** skal vi be brukeren installere det selv, eller tilby en «hjelp meg»-veiviser som åpner riktige sider?
5. **Signering:** er du villig til å kjøpe kode-signeringssertifikat, eller lever vi med SmartScreen-advarselen inntil videre?
6. **Tjeneste:** oppstartsoppgave (enkelt, kjører når bruker er innlogget) eller ekte Windows-tjeneste (kjører før innlogging, men krever mer)?
