# Nimay — designsystem

**Versjon:** 1.0 (designkonsept)
**Dato:** 28. november 2026
**Plattform:** Native Android, Kotlin + Jetpack Compose (`minSdk 29`, anbefalt reelt gulv API 31, `targetSdk 36`)
**Referanseenhet:** Motorola Moto G86 Power 5G — 6,67", 1220×2712 px, 446 ppi, **360 dp bredde** i standard skalertetthet
**Designspråkets navn:** **Varm ro**

---

## 0. Status: hva som er konsept, og hva som er kode

Dette er viktig å ikke blande. Ingenting i denne leveransen er produktkode.

| Del | Status | Betydning |
|---|---|---|
| `DESIGN.md` (dette dokumentet) | **Designkonsept** | Spesifikasjon og begrunnelse. Skal godkjennes før implementering. |
| `mockups.html` | **Designkonsept, statisk HTML** | Visuell referanse for godkjenning. HTML/CSS/JS er *ikke* produktteknologi og skal ikke gjenbrukes i appen. Ingen WebView i produktet. |
| `BEGRUNNELSE.md` | **Designkonsept** | Valg, forkastede valg, og hva som må testes på ekte enhet. |
| Kotlin/Compose-kode | **Ikke levert** | Appendix A viser *foreslått* tokenstruktur. Den er ikke kompilert, ikke testet, og ikke en del av leveransen. |
| Målinger i mockupen (kontrast, dp, sp) | **Beregnet, ikke målt på enhet** | Kontrast er regnet ut med WCAG-formelen. Alt annet må verifiseres på fysisk telefon. |

**Kjente avvik mellom mockup og tenkt produkt:**

1. Mockupen bruker **systemfont-stack** (pålagt i oppgaven). Produktet skal bruke **Schibsted Grotesk + Fraunces + JetBrains Mono**. Bokstavformene i mockupen er derfor ikke identiske med sluttresultatet, og tekstbredder vil endre seg noe. Se §3.
2. Mockupen er HTML i en nettleser. Produktet er Compose. Skygger, tekstglatting og animasjonskurver oppfører seg ikke likt.
3. Mockupen viser **ett** skjermbilde per tilstand. Produktet må håndtere alle tilstander i §12.

---

## 1. Designretningen i én setning

> **Nimay er et rolig, varmt sted i en mørk telefon — ikke en lysende AI-demo.**

Vi bygger på fire sanselige lag som gjør en assistent «dyr» uten å gjøre den støyende: **statusfaser, lydvisualisering, haptikk og typografi.** Det er de samme fire lagene ChatGPT Voice, Gemini Live og Claude bruker. Vi kopierer lagene, ikke uttrykket.

---

## 2. Visuell retning og begrunnelse

### 2.1 Hvorfor dette føles premium — og ikke generisk

Premium i en assistent er ikke dekor. Det er **presisjon i det som skjer når noe skjer**. Fire konkrete ting gjør jobben:

| # | Grep | Hvorfor det leser som premium | Hvorfor det ikke er generisk |
|---|---|---|---|
| 1 | **Varm nær-svart, ikke blå-svart** | Svart med et snev av brun/oker føles som et rom, ikke som en skjerm. Kall blå-svart leser som «utviklerverktøy». | Nesten alle AI-apper bruker kjølig #0A0A0F eller ren #000. Vår base er `#14120F`. |
| 2 | **To skriftfamilier med ulikt temperament** | En myk serif til overskrifter + en norsk grotesk til tekst gir en «publiseringshus»-følelse i stedet for «tech-startup». | Material-apper har én familie. Serif i en Android-assistent er et bevisst brudd. |
| 3 | **Fargestillhet som bærer mening** | Bare tre meningsbærende farger. Når farge brukes, betyr det noe. | De fleste assistenter bruker farge som pynt (gradienter, glød, regnbue). |
| 4 | **Overflaten kan stå helt stille** | Ingenting animerer når ingenting skjer. Stillhet er det dyreste signalet i et grensesnitt. | Konkurrentene har konstant pulserende elementer. Det er billig, distraherende og tapper batteri. |

### 2.2 Kjerneideen: varm/kald-aksen

Dette er det ene grepet som gir Nimay en egen identitet, og det løser et reelt problem: en talemodus har **elleve faser**, og elleve farger ville blitt et fuglebur.

> **Temperatur forteller hvem som har ordet.**
> **Varm** (rav) = et menneske er i samtalen: Nimay lytter, eller Nimay snakker.
> **Kald** (fjord) = maskinen jobber: forstår, husker, tenker, søker, utfører.
> **Nøytral** (grå) = ingenting skjer akkurat nå: venter i kø, laster modell, offline.

Brukeren får dermed svar på det ene spørsmålet som betyr noe i en talemodus — *«hører den meg, eller holder den på med noe?»* — uten å lese en eneste tekstlinje. Det er en semantisk regel, ikke en dekorativ en. Den kan testes: bytt fase, spør en femåring om Nimay hører etter.

### 2.3 Hvorfor akkurat disse tre fargene

- **Rav (`#D9A566`)** — lyset i vinduet. Varmt, menneskelig, høyt nok i kontrast (8,48:1 på bakgrunn) til å bære både tekst og knappeflate. Bevisst *ikke* mettet gult: `#FFB800`-familien leser som advarsel og som «AI-demo 2023».
- **Fjord (`#8FB0AA`)** — våt stein, ikke teknisk blå. Kjølig nok til å skille seg fra rav, grønn-grå nok til å ikke bli «SaaS-blå». Brukes *kun* på maskinens arbeid.
- **Leire (`#D9887B`)** — jordrød feilfarge. Ikke `#DC2626`: den røde er så vanlig at den leser som en standardkomponent, og den er for hard for en familieapp.

**Vi innførte bevisst ingen egen advarselsfarge.** En fjerde varm gul-oransje ville kollidert med rav (målt luminansforhold 1,11:1 — de er nesten samme farge). Advarsler bruker i stedet rav + advarselsikon + tekst. Færre meningsbærende farger = tydeligere språk.

### 2.4 Det vi bevisst ikke gjør

| Forkastet | Hvorfor |
|---|---|
| **AI-lilla** (`#7C3AED` / `#6366F1`) | Verktøyets egen anbefaling foreslo dette. Det er den mest brukte fargen i kategorien, og leser som «enda en LLM-wrapper». |
| **Neon / regnbuegradient** | Leser som AI-demo 2023, ikke premium. Krever også høyere lysstyrke = dårligere batteri og vondt i mørket. |
| **Glassmorfisme / blur-lag i fleng** | Krever `RenderEffect`, koster GPU på en Mali-G615 MC2, og gjør kontrast vanskelig å garantere. Én enkelt scrim er nok. |
| **Fullskjerms orb** | ChatGPT fjernet nettopp dette fordi skjermbyttet føltes som et brudd. Vår visualisering er kompakt og ligger i en flate som kan kollapses. |
| **Konstant pulserende bakgrunn / partikler** | Batteri, distraksjon, og det motsatte av «rolig». Gemini krympet visualiseringen for å gi plass til innholdet. |
| **Material 3-standardkomponenter** | Se §2.5. |
| **Kort som innpakning av alt** | Se §6.4. |
| **Falske fremdriftslinjer** | Se §8.4. Dette er en hard regel, ikke en anbefaling. |
| **Emoji som ikoner** | Inkonsistent på tvers av enheter og skjermlesere. |

### 2.5 Forholdet til Material 3

Vi bruker Material 3 som **grunnmur** — ikke som uttrykk. Det er et bevisst valg, ikke latskap:

**Vi beholder fra M3:** `ColorScheme`/`Typography`/`Shapes` som tokenmekanisme, `Modifier.semantics`, fokus- og tilgjengelighetsmaskineriet, `MaterialTheme`-innpakningen, systemintegrasjon (predictive back, edge-to-edge-insets, dynamisk farge avslått).

**Vi overstyrer:** alle farger, hele typeskalaen, alle former, og M3s standardbevegelse (`MotionScheme` erstattes med Nimays egne kurver).

**Vi bruker ikke i standardform:** `Card`, `ElevatedCard`, `NavigationBar`, `TopAppBar`, `FloatingActionButton`, `AssistChip`. Vi lager egne komponenter for taleknappen, faseindikatoren, listraden, daglinjen og composer-feltet — se §11.

**Dynamisk farge (`dynamicColor`) er slått av.** En familieassistent skal se lik ut på alle familiens telefoner. Det er en del av identiteten.

---

## 3. Typografi

### 3.1 Skriftfamilier

| Rolle | Familie | Kilde | Vekter | Hvorfor |
|---|---|---|---|---|
| **Display og titler** | **Fraunces** | Google Fonts (variabel: `opsz`, `wght`, `SOFT`, `WONK`) | 400, 500 | En myk, lavkontrast-serif med stor x-høyde. Varm og redaksjonell uten å bli bryllupsinvitasjon. Variabelaksene lar oss skru den *rolig*: `SOFT 40`, `WONK 0`. |
| **Brødtekst og UI** | **Schibsted Grotesk** | Google Fonts (variabel) | 400, 500, 600 | Norsk-designet grotesk (Schibsted/Kilotype). Det er en ekte identitetsforankring, ikke et tilfeldig valg av «nøytral sans». Har æøå i alle vekter. |
| **Kode og mono** | **JetBrains Mono** | Google Fonts | 400, 500 | Tydelig `0/O` og `1/l/I`-skille. Brukes bare i kodeblokker, ID-er og tekniske verdier. |

**Fallback-kjede (må fungere hvis fontene ikke er lastet — f.eks. før første oppstart):**

```
Fraunces        → "Iowan Old Style", Charter, Georgia, ui-serif, serif
Schibsted Grotesk → system-ui, "Segoe UI", Roboto, sans-serif
JetBrains Mono  → ui-monospace, "Cascadia Mono", "Roboto Mono", monospace
```

**Regler:**
- Maksimum **to** tekstfamilier + mono. Aldri en tredje.
- Fraunces brukes **bare** ved ≥20 sp. Under det blir den grov og vanskelig å lese.
- Fraunces brukes **aldri** til brødtekst, etiketter, knapper eller tall i lister.
- Tall i tid, datoer, mengder og lister settes med `tabular-nums` slik at kolonner ikke hopper.

### 3.2 Skala

Alle størrelser i `sp` (skalerer med systemets tekststørrelse). Linjehøyde i `sp`.

| Token | Størrelse | Linjehøyde | Vekt | Sporing | Bruk |
|---|---|---|---|---|---|
| `display/l` | 36 | 40 | Fraunces 400 | −1 % | Faseoverskrift i talemodus, tomtilstander. Aldri tekst som kan bli lang. |
| `display/m` | 30 | 36 | Fraunces 400 | −1 % | Hilsenen på Hjem («God kveld, Ingrid»). |
| `title/l` | 24 | 30 | Fraunces 500 | −0,5 % | Skjermtittel: «Innstillinger», «Samtaler». |
| `title/m` | 20 | 26 | Fraunces 500 | 0 | Seksjonsoverskrift: «I dag», «I kveld». |
| `title/s` | 17 | 24 | Schibsted 600 | 0 | Radtittel i UI: «Handleliste», innstillingskategori. |
| `body/l` | 16 | 26 | Schibsted 400 | 0 | Lesetekst i chat og assistentens svar. **Dette er standard lesestørrelse.** |
| `body/m` | 15 | 22 | Schibsted 400 | 0 | Standard UI-tekst, listeelementer. |
| `label/l` | 14 | 20 | Schibsted 500 | 0 | Knappetekst, faner, kompakte handlinger. |
| `label/s` | 13 | 18 | Schibsted 500 | 0 | Sekundærmeta: klokkeslett, varighet, «2 av 3». |
| `micro` | 11 | 14 | Schibsted 600 | +8 % (versal) | Overlinjer: «I DAG», «KILDER». Maks 3–4 ord. |
| `mono/m` | 13 | 21 | JetBrains Mono 400 | 0 | Kodeblokker, ID-er, tekniske verdier. |

**Om negativ sporing:** den generelle regelen er null sporing. Unntaket er `display/*` og `title/l` (≥24 sp), der optisk sporing kreves for at store bokstaver ikke skal gli fra hverandre. **Aldri negativ sporing under 24 sp** — det gjør norsk tekst (særlig «ø» og «å») tett og uleselig.

### 3.3 Tekstbredde og ombrytning

- Maks linjelengde i chat: **ca. 42–48 tegn** ved 360 dp. Det er oppnådd med 20 dp sidekant og `body/l`.
- Lange norske sammensatte ord («barnehageåpningstider») må kunne brytes: `hyphens: auto` med `lang="nb"` i Compose tilsvarende `LineBreak`/`Hyphens` (API 23+). Testes med de lengste ordene i ordlisten, ikke med «Hei».
- Ingen tekst skal kunne klippes av en fast høyde. Se §10.4.

---

## 4. Farger

### 4.1 Nøytralrampe — mørk (primær)

Varm gråskala, ikke nøytral grå og ikke blå.

| Token | HEX | Bruk |
|---|---|---|
| `n-1000` | `#0E0D0B` | `bg/base` — bak alt som ligger under et ark. Vises bare i kanter. |
| `n-950` | `#14120F` | `bg/standard` — appens bakgrunn. **Standard.** |
| `n-900` | `#1A1714` | `flate/1` — grupperte listerader, kortflate (kun for gjentatte grupper). |
| `n-850` | `#221E1A` | `flate/2` — hevet: ark, dialoger, composer, verktøykall. |
| `n-800` | `#2B2621` | `flate/3` — valgt rad, trykket flate, aktivt menyelement. |
| `n-700` | `#3D342B` | `kant/hårfin` — delelinjer. Bevisst lav kontrast (1,54:1); skal antyde, ikke ramme inn. |
| `n-600` | `#786C5B` | `kant/felt` — **essensiell** kant: inndatafelt, avkrysningsboks, bryterspor. Se §10.1. |
| `n-550` | `#6E655A` | `tekst/deaktivert` — 3,27:1. Under AA, som er tillatt for deaktivert, men over 3:1 så det fortsatt er lesbart. |
| `n-400` | `#948A7C` | `tekst/tertiær` — 5,51:1. Klokkeslett, meta, hjelpetekst. |
| `n-300` | `#B5AB9D` | `tekst/sekundær` — 8,26:1. Innledninger, sitat, sekundær tekst. |
| `n-100` | `#F2EDE6` | `tekst/primær` — 16,05:1. Varm off-white, ikke `#FFFFFF`. |

### 4.2 Meningsbærende farger

| Token | HEX | Mørk | Lys | Betydning |
|---|---|---|---|---|
| `rav` | `#D9A566` | 8,48:1 | — | **Menneskelig nærvær og handling.** Primærknapp, fokus, lytter, snakker, vellykket bekreftelse. |
| `rav/trykket` | `#C2904F` | — | — | Trykket tilstand av rav-flate. |
| `rav/på` | `#1A1206` | 8,41:1 mot rav | — | Tekst/ikon *oppå* rav-flate. |
| `rav/dempet` | `#2A2118` | — | — | Rav-flate med lav intensitet: valgt rad, merke med svak fylling. |
| `fjord` | `#8FB0AA` | 7,98:1 | — | **Maskinen arbeider.** Forstår, husker, tenker, søker, utfører. |
| `fjord/dempet` | `#1B2422` | — | — | Dempet flate for arbeidsstatus. |
| `leire` | `#D9887B` | 6,91:1 | — | **Noe gikk galt.** Feil, avvist, mangler tillatelse. |
| `leire/dempet` | `#2A1C19` | — | — | Dempet flate for feillinje. |
| `nøytral` | `#9C9285` | 6,11:1 | — | **Ingenting skjer nå.** Venter i kø, laster modell, offline. |

**Kontrast, målt** (WCAG 2.2, sRGB, verifisert med beregning — ikke øyemål):

| Kombinasjon | Forhold | Krav | Status |
|---|---|---|---|
| `tekst/primær` på `bg/standard` | 16,05:1 | 4,5 | OK |
| `tekst/primær` på `flate/1` | 15,33:1 | 4,5 | OK |
| `tekst/primær` på `flate/2` | 14,21:1 | 4,5 | OK |
| `tekst/sekundær` på `bg/standard` | 8,26:1 | 4,5 | OK |
| `tekst/tertiær` på `bg/standard` | 5,51:1 | 4,5 | OK |
| `rav` som tekst på `bg/standard` | 8,48:1 | 4,5 | OK |
| `rav/på` på `rav` | 8,41:1 | 4,5 | OK |
| `fjord` som tekst på `bg/standard` | 7,98:1 | 4,5 | OK |
| `leire` som tekst på `bg/standard` | 6,91:1 | 4,5 | OK |
| `nøytral` som tekst på `bg/standard` | 6,11:1 | 4,5 | OK |
| `kant/felt` mot `bg/standard` | 3,65:1 | 3,0 | OK |
| `kant/felt` mot `flate/2` | 3,23:1 | 3,0 | OK |
| `fokusring` (`#F5E6CF`) mot `bg/standard` | 15,23:1 | 3,0 | OK |

> **Merknad om `kant/felt` = `#786C5B`:** den er mer synlig enn de fleste mørke design bruker på inndatafelt. Det er en bevisst prioritering. En familie bruker denne appen på kjøkkenbenken, i bilen og i halvmørket om kvelden. En «elegant» nesten-usynlig feltkant er et tilgjengelighetsproblem vi ikke tar. Konsekvensen er at felt leses som felt — det er riktig.

> **Merknad om fokusring:** fokusringen tegnes **alltid med 2 dp luft** mellom komponenten og ringen. Da måles kontrasten mot bakgrunnen (15,23:1) og ikke mot knappeflaten. Unntaket er fokus *inne i* en rav-flate: der brukes `rav/på` (`#1A1206`, 8,41:1) som innfelt ring.

### 4.3 Lys modus — utledning

Lys modus er ikke en invertering. Prinsippet er: **behold varmen, snu lysretningen.**

| Regel | Mørk | Lys |
|---|---|---|
| Nøytralrampe | varm, synkende lyshet fra tekst til bakgrunn | samme varme hue, stigende lyshet fra tekst til bakgrunn |
| Rav | `#D9A566` (lys på mørk) | `#8A5A22` (mørk på lys) — 5,32:1 |
| Tekst på rav-flate | `#1A1206` | `#FFF8EC` — 5,58:1 |
| Fjord | `#8FB0AA` | `#3F6660` — 5,79:1 |
| Leire | `#D9887B` | `#A8412F` — 5,48:1 |
| Nøytral | `#9C9285` | `#6B6154` — 5,48:1 |
| Dybde | flate-trinn (`#14120F`→`#1A1714`→`#221E1A`→`#2B2621`) | ekte skygge, ingen flate-trinn |
| Kant/hårfin | `#3D342B` (1,54:1) | `#E7E0D5` (1,19:1) |
| Kant/felt | `#786C5B` (3,65:1) | `#968975` (3,10:1) |

**Lys modus-tokens, fullt:**

| Token | HEX | Kontrast |
|---|---|---|
| `L-base` | `#EDE8DF` | bakgrunn bak ark |
| `L-bg` | `#F6F3EF` | appbakgrunn (varm papir) |
| `L-flate/1` | `#FDFBF8` | lister/kort |
| `L-flate/2` | `#FFFFFF` | ark, dialog, composer |
| `L-flate/3` | `#EDE8DF` | valgt rad |
| `L-kant/hårfin` | `#E7E0D5` | delelinje |
| `L-kant/felt` | `#968975` | essensiell kant (3,10:1) |
| `L-tekst/primær` | `#1C1917` | 15,81:1 |
| `L-tekst/sekundær` | `#5C5449` | 6,73:1 |
| `L-tekst/tertiær` | `#756B5D` | 4,73:1 |
| `L-tekst/deaktivert` | `#A79C8B` | — (unntatt) |

Mørk modus er **standard** og den modusen som først skal godkjennes. Lys modus er en utledning som må kontrasttestes på nytt (den er testet her, men ikke på enhet).

### 4.4 Farger som ikke er tillatt

- Ingen farge utenfor §4.1–4.3 i produktet.
- Ingen gradient som bakgrunn på flater. Det finnes **én** gradient i systemet: en radial «nærværsglød» bak talevisualiseringen. Se §8.6.
- Ingen aksentfarge på feil. Feil er alltid `leire`.
- Ingen farge alene som status. Alltid farge **+** form **+** tekst. Se §8.3.

---

## 5. Rom og avstand

### 5.1 Spacing-skala

| Token | dp | Bruk |
|---|---|---|
| `space/2` | 2 | Optisk korreksjon: luft mellom fokusring og komponent. |
| `space/4` | 4 | Optisk: ikon mot tekst i mikrorader, luft i merker. |
| `space/8` | 8 | **Grunnenhet.** Mellom ikon og tekst, mellom nære elementer, inni knapper. |
| `space/12` | 12 | Tette rader: mellom to linjer i samme listeelement. |
| `space/16` | 16 | Standard innvendig luft i rader og paneler. |
| `space/20` | 20 | **Skjermkant (gutter).** Se §5.2. |
| `space/24` | 24 | Mellom seksjoner. |
| `space/32` | 32 | Mellom store seksjoner; over/under taleknappen. |
| `space/48` | 48 | Pusterom rundt primærhandlingen. |
| `space/64` | 64 | Toppluft i tomtilstander. |

Alle marger og avstander er multipler av **4**. Multipler av 8 er standard; 4 og 12 er optiske unntak.

### 5.2 Hvorfor 20 dp skjermkant

16 dp (Material-standard) får appen til å se ut som en standardapp på 360 dp. 24 dp stjeler for mye av en smal skjerm. 20 dp gir 320 dp tekstbredde — ca. 42–48 tegn på `body/l` — som er innenfor det som er behagelig å lese. Det er en bevisst avvikelse fra 8-rytmen, dokumentert her, ikke en glipp.

### 5.3 Høyde og layoutsone

| Sone | Høyde | Regel |
|---|---|---|
| Statuslinje | systemets | Edge-to-edge. Innhold legges aldri under ikonene. |
| Toppområde | 56 dp (uten tittel) / 88 dp (med `display/m`) | Skal kunne kollapse ved scroll. |
| Innhold | fleksibelt, scroller | Kommer aldri under bunnsonen. |
| Bunnsone (navigasjon) | 56 dp + systemets gestinset | `navigationBarsPadding()`. |
| Bunnbrygge med taleknapp (Hjem) | 96 dp knapp + etikett + tekstchat-inngang ≈ 170 dp | Ligger over navigasjonen, ikke i den. Se §10.2. |

---

## 6. Radius, rammer og dybde

### 6.1 Radius

| Token | dp | Bruk |
|---|---|---|
| `radius/xs` | 6 | Merker, små ikonflater, kodeblokk-hjørner |
| `radius/s` | 10 | Inndatafelt, små knapper, trykkflate for rad |
| `radius/m` | 14 | Paneler og grupperte lister som faktisk er én flate |
| `radius/l` | 20 | Bunnark, dialoger, store flater |
| `radius/full` | 999 | Taleknapp, piller, avatarer, fremdriftslinjer |

**Om avviket fra «radius ≤ 8»:** 8 dp på alle flater leser som en utviklerapp på 360 dp, særlig kombinert med varm bakgrunn. Vi bruker 10/14/20 fordi det er der moderne premium-Android ligger. Det er fem trinn og ingen flere — ingen «nesten lik» radius.

### 6.2 Elevasjon

| Token | Mørk modus | Lys modus | Brukes av |
|---|---|---|---|
| `elev/0` | ingen skygge, `bg/standard` | ingen skygge | Alt fast innhold |
| `elev/1` | ingen skygge. `flate/1` + 1 dp `kant/hårfin` | skygge `0 1dp 2dp rgba(28,25,23,0.06)` | Grupperte lister, daglinjen |
| `elev/2` | skygge `0 12dp 40dp rgba(0,0,0,0.55)` + `flate/2` | skygge `0 8dp 24dp rgba(28,25,23,0.10)` | Bunnark, dialog |
| `elev/3` | skygge `0 8dp 24dp rgba(0,0,0,0.45)` + 1 dp `rgba(255,255,255,0.06)` | skygge `0 4dp 12dp rgba(28,25,23,0.08)` | Flytende taleknapp over innhold |

**Regel:** mørk modus uttrykker dybde med **flate-trinn**, lys modus med **skygge**. Aldri begge samtidig. En skygge på `#14120F` er nesten usynlig — den koster render-tid uten å gjøre jobben.

### 6.3 Rammer

Systemet har tre kanter og ingen flere:
- `kant/hårfin` (1 dp, lav kontrast) — delelinjer. Skal *antydes*, ikke ramme inn.
- `kant/felt` (1 dp, ≥3:1) — essensielle grenser: inndatafelt, avkrysningsboks, bryterspor.
- `fokusring` (2 dp, med 2 dp luft) — bare ved tastatur-/D-pad-fokus.

Ingen flate har ramme på alle fire sider med mindre den er et interaktivt felt.

### 6.4 Kort-regelen

> **Kort er et verktøy for *gjentatte, likeverdige* enheter. Ikke for innpakning.**

- En enkeltoppgave, en enkelt påminnelse eller én værmelding får **aldri** et kort. Den er en rad.
- Et kort skal ha ≥2 likeverdige elementer, ellers er det en rad.
- **Aldri kort i kort.**
- Et kort har `flate/1` + `radius/m` — ikke skygge og ikke ramme.
- Dagoversikten på Hjem er **ikke** en kortstabel. Den er én daglinje. Se `mockups.html`.

Dette er grunnen til at Hjem-skjermen kan romme avtaler, påminnelser, gjøremål, handleliste, vær og et forslag uten å se stappfull ut: bare **én** av dem er et kort (handlelisten, fordi den er en liste med avkrysninger), og resten er linjer i en tidslinje.

---

## 7. Ikonografi

- **Bibliotek:** **Phosphor Icons** — primær. **Heroicons** — dokumentert backup. Begge er ensartede, har rundede ender og finnes som rene vektorer.
- **Material Symbols brukes ikke i appens eget språk.** Unntatt der plattformen krever det (systemtilbake, delingsark).
- **Stil:** lineær, 1,75 dp optisk strek på 24 dp-grid. Konsistent strek på alle størrelser — vi skalerer ikke streken ned sammen med ikonet.
- **Størrelser:** `icon/s` 16 dp · `icon/m` 20 dp · `icon/l` 24 dp · `icon/xl` 28 dp (bare faseglyfer).
- **Trykkflate:** er ikonet under 24 dp, utvides trykkflaten til minimum 48×48 dp med `hitSlop`. Se §10.2.
- **Aldri emoji som strukturelt ikon.** Aldri egenkomponerte symboler for kjente handlinger.
- **Fyll vs. strek:** strek i navigasjon og lister; fyll bare for *aktiv* tilstand i bunnavigasjonen — og da i rav, aldri i en annen farge.

Faseglyfer (28 dp, ett per fase, alle lineære og i fasefargen): `lytter` = mikrofon, `forstår` = tre bølger som samles, `hukommelse` = tre prikker i bane, `tenker` = tre prikker, `søker` = jordklode, `utfører` = tannhjul, `kø` = to stablete linjer, `laster` = nedoverpil, `snakker` = høyttaler, `feil` = brutt sirkel, `offline` = skråstrek-over-sky.

**Merk:** faseglyfen er *sekundær*. Faseteksten er primær. Se §8.3.

---

## 8. Bevegelse

### 8.1 Varigheter

| Token | ms | Bruk |
|---|---|---|
| `dur/instant` | 90 | Trykkrespons, etikettbytte, avkrysning |
| `dur/quick` | 160 | Farge-/bakgrunnsskifte, merke som forsvinner |
| `dur/base` | 240 | Innhold som kommer inn, rad som utvides, faseovergang rav→fjord |
| `dur/slow` | 360 | Bunnark, skjermovergang, kollaps |
| `dur/breath` | 3200 | Pustesyklus for «lytter» og «snakker» |
| `dur/spin` | 2400 | Én rotasjon for ubestemt arbeidsindikator |

Ingen inn-/utgangsanimasjon er lengre enn **400 ms**. Gemini bremset bevisst ned startanimasjonen til «hypnagogisk» følelse — vi låner *roligheten*, ikke tregheten. Over 400 ms føles appen treg, ikke dyr.

### 8.2 Easing

| Token | Kurve | Bruk |
|---|---|---|
| `ease/standard` | `CubicBezier(0.2, 0.0, 0.0, 1.0)` | Standard for alt som ikke er spesifisert |
| `ease/enter` | `CubicBezier(0.05, 0.7, 0.1, 1.0)` | Innkommende flater og ark |
| `ease/camin` | `CubicBezier(0.37, 0.0, 0.28, 1.0)` | **Nimays signaturkurve.** Pust, ringradius, amplitude. Myk uten å bli slapp. |
| `ease/exit` | `CubicBezier(0.3, 0.0, 1.0, 1.0)` | Utgående. Skal alltid være raskere enn innkommende. |

### 8.3 Fasegrammatikken — hvordan elleve faser ser forskjellige ut uten elleve farger

Formen er med vilje **smal**. Faser skilles i denne rekkefølgen: **navn → glyfe → kadens**, og bare deretter **temperatur**. Aldri ved at formen byttes ut.

| Fase | Temp | Form | Bevegelse | Tekst (norsk) | Haptikk |
|---|---|---|---|---|---|
| `lytter` | rav | amplitude-ring + 5 lydbarer | barer følger faktisk RMS fra mikrofonen | «Lytter …» | lett (én tick ved start) |
| `forstår` | rav→fjord | barene fryser og krymper | 240 ms overgang | «Forstår …» | dobbel tick |
| `hukommelse` | fjord | tynn ring + 3 prikker i bane | prikker roterer, 2400 ms/runde | «Henter det jeg husker» | ingen |
| `tenker` | fjord | tynn ring med 270°-bue | rotasjon, 2400 ms/runde | «Tenker …» | ingen |
| `søker` | fjord | ring + horisontal hårfin skann | skann 1800 ms, frem og tilbake | «Søker på nettet» + glyfe | ingen |
| `utfører` | fjord | ring + rytmisk to-stegs puls | 900 ms per steg | «Utfører: legg til i handleliste» | medium ved fullført |
| `venter i kø` | nøytral | **statisk** ring, ingen rotasjon | **ingen bevegelse** | «Venter · plass 2 av 3» | ingen |
| `laster modell` | nøytral | hårfin linje, bestemt hvis bytes kjent | bare reell fremdrift | «Laster modell · 412 av 730 MB» | ingen |
| `snakker` | rav | amplitude-ring + barer | barer følger TTS-ens utnivå | «Snakker» + tekstlig speiling | medium ved start |
| `offline` | nøytral | ingen ring. Bare prikk + glyfe | **ingen** | «Offline · bruker lokal modell» | ingen |
| `feil` | leire | ringen brytes i to buer med 40° gap | **ingen** (statisk brudd) | «Fikk ikke svar» + handling | tung |

**Farge alene er aldri nok.** Hver fase har tekst + glyfe + form. En bruker som ikke skiller rav fra fjord skal fortsatt kunne lese fasen.

### 8.4 HARD REGEL: faser drives av ekte backend-hendelser

Dette er systemets viktigste bevegelsesregel, og brudd på den er en defekt — ikke en smaksak.

1. **Hver faseendring skyldes en hendelse fra runtime, ikke en timer.** `lytter → forstår` skjer når VAD-en faktisk har avsluttet en ytring. `forstår → tenker` når ASR-en faktisk har levert en transkripsjon. `tenker → snakker` når TTS-ens første lydbuffer faktisk er klar.
2. **Det er ikke lov å sekvensere faser for å «se levende ut».** Hvis tjenesten svarer på 80 ms, skal brukeren se 80 ms med arbeid — ikke en innstudert dans på 1,5 s.
3. **Det er ikke lov med fremdrift som ikke er målt.** Ubestemt arbeid viser ubestemt indikator (roterende bue). Bestemt arbeid (modellnedlasting, opplasting) viser reell `bytes/max`. **Ingen falske prosenttall. Ingen falske linjer.**
4. **Kø vises som posisjon og årsak, ikke som linje.** «Venter · plass 2 av 3 — starter når forrige svar er ferdig». En posisjon er en kjent størrelse. En linje for kø er en løgn.
5. **Minimumsvisningstid er bare tillatt for å hindre flimmer.** Faser som varer under 120 ms får coalesce (hopp over, eller hold i 120 ms). Det er lov. Det er *ikke* lov å holde igjen en fase for å «vise» den.
6. **Ved usikkerhet: si det.** Varer arbeidet over 4 s, legges en tekstlinje til: «Dette tar litt lenger tid enn vanlig.» Ikke en ny animasjon.
7. **Animér aldri forbi en feil.** Kommer det en feil, stopper bevegelsen i samme frame. En ring som fortsetter å snurre etter at noe har feilet er den tydeligste løgnen grensesnittet kan fortelle.

### 8.5 Hva som animeres, og hva som ikke animeres

**Animeres:**
- amplitude-ringens radius og opasitet (fra reell RMS, 80 ms attack / 220 ms release)
- ringens rotasjon — *kun* i ubestemte faser
- faseetikett: kryssfade 90 ms + 4 dp vertikal forskyvning
- trykkrespons: skala 0,97 over 90 ms
- bunnark: inn/ut 360 ms, `ease/enter`
- merke/etikett som legges til eller fjernes (160 ms)
- tekst som strømmer inn i chat: vises uten animasjon på bokstavene (ingen «skrivemaskin»)

**Animeres IKKE:**
- **Layouthøyder og reflow.** Ingen rad skal vokse animert. Det flytter teksten brukeren leser.
- **Scrollposisjon under strømming.** Auto-scroll skal aldri kjempe mot brukerens finger. Er brukeren scrollet opp, blir hen stående.
- **Hele skjermen ved fasebytte.** Ingen kryssfade av skjermen.
- **Bunnavigasjon og faner.** Ingen glidende indikator.
- **Tall som teller opp.** Et tall vises ferdig.
- **Gradienter som beveger seg.**
- **Noe element uten en backend-hendelse bak seg.**
- **Loopende bevegelse i hvile.** Når Nimay er `offline` eller `venter i kø`, skal flaten kunne stå helt stille. Dette er både et designprinsipp og et batteriprinsipp.

### 8.6 Den ene gradienten

Bak talevisualiseringen ligger en radial glød:

```
background: radial-gradient(circle at 50% 50%,
            rgba(217,165,102,0.09) 0%,
            rgba(217,165,102,0.03) 45%,
            transparent 70%);
```

Regler: maks **9 % alfa**, diameter maks **280 dp**, sentrert på visualiseringen, fargen følger fasens temperatur (fjord-glød i arbeidsfaser, rav-glød i tale). Den animeres ikke separat — den følger ringens opasitet. Dette er systemets eneste gradient og den skal ikke finnes andre steder.

### 8.7 Redusert bevegelse

Aktiveres når `Settings.Global.ANIMATOR_DURATION_SCALE == 0` **eller** brukeren slår på «Reduser bevegelse» i Innstillinger → personlighet/stemme.

| Normalt | Redusert |
|---|---|
| amplitude-ring pulserer kontinuerlig | ringen står stille i fast størrelse |
| lydbarer beveger seg per frame | 3 diskrete høyder, oppdatert maks 6 ganger i sekundet |
| roterende bue | statisk bue + fasetekst |
| bunnark glir | vises direkte |
| trykkrespons skalerer | bare fargeendring |

Funksjonalitet er identisk. **Ingen informasjon skal bare finnes i bevegelsen.**

---

## 9. Haptikk

### 9.1 Nivåer

| Token | Grunnlag | Ca. varighet | Amplitude | Brukes til |
|---|---|---|---|---|
| `haptikk/lett` | `EFFECT_TICK` | 12–18 ms | ~60 | Avkrysning i handleliste, valg av merke, start av `lytter` |
| `haptikk/medium` | `EFFECT_CLICK` | ~40 ms | ~110 | Start/stopp lytting, send melding, åpne/lukke bunnark, fullført verktøykall |
| `haptikk/tung` | `EFFECT_HEAVY_CLICK` | ~60 ms | ~180 | **Avbrytelse midt i tale**, destruktiv bekreftelse, feil |
| `haptikk/dobbel` | `createWaveform([0, 18, 70, 26, 92], [-1, 0, -1, 0, -1])` | ~95 ms | variabel | `lytter → forstår`: «nå har jeg hørt deg» |

### 9.2 Kobling til fasene

Haptikk markerer **brukerens handlinger** og **faseoverganger som betyr noe for brukeren**. Ikke maskinens innmat.

| Hendelse | Nivå | Merknad |
|---|---|---|
| Trykker taleknappen → `lytter` | medium | Bekrefter at mikrofonen er på. Viktigst av alle. |
| VAD avslutter ytringen → `forstår` | dobbel | Forteller at det er trygt å slutte å snakke. |
| `forstår → tenker → søker` | **ingen** | Maskinarbeid. Skal ikke vibrere. |
| `tenker → snakker` (første lyd) | medium | Men **undertrykkes** hvis `forstår` kom <500 ms før. |
| Bruker trykker «Avbryt» mens Nimay snakker | tung | Må føles at den faktisk stoppet. |
| Fullført verktøykall («lagt til i handleliste») | medium | Samme øyeblikk som `leire`/`rav`-bekreftelsen vises. |
| Feil | tung | Alltid. Aldri bare visuelt. |
| Avkrysning / merkevalg | lett | |
| Scroll, amplitude, rotasjon | **aldri** | Bevegelse skal ikke vibrere. |

### 9.3 Regler

- **Maks én haptisk hendelse per 300 ms.** Vibrasjon som kommer for tett blir støy.
- **Én haptisk hendelse per brukerintensjon.** Ikke per animasjonsframe, ikke per fase.
- **Tilgjengelighet:** vis bryteren bare hvis `VibratorManager.defaultVibrator.hasVibrator()` **og** `VibrationEffect.areEffectsSupported()`. Dette er ChatGPTs grep: en innstilling som bare finnes der den virker, er mer troverdig enn en som finnes overalt.
- **Standard:** på for `medium` og `tung`; på for `lett` bare hvis systemets haptikk er slått på (`Settings.System.HAPTIC_FEEDBACK_ENABLED`). `dobbel` arver `lett`.
- **Egen bryter** i Innstillinger → Personlighet og stemme → «Kjenn at Nimay svarer».
- **Aldri haptikk når appen ikke har fokus**, eller i `offline`-modus for maskinarbeid.

---

## 10. Tilgjengelighet

### 10.1 Kontrast

- Brødtekst ≥ **4,5:1**; store tekster (≥24 sp, eller ≥19 sp fet) ≥ **3:1**.
- Essensielle UI-grenser ≥ **3:1** (`kant/felt`, fokusring, ikoner som bærer betydning).
- **Alle** kombinasjoner i §4.2 er målt, ikke antatt. Ved nye tokens: mål på nytt.
- Designtokens skal aldri hardkodes per skjerm — kun semantiske tokens. Det er dette som gjør at lys modus ikke driver fra mørk.

### 10.2 Trykkflater

- Minimum **48×48 dp** for alt som kan trykkes. Dette gjelder også 16 dp-ikoner og små merker: den *visuelle* flaten kan være 24 dp, men trykkflaten utvides med `hitSlop`/`minimumInteractiveComponentSize`.
- Minimum **8 dp** luft mellom to trykkflater.
- Trykkrespons innen **90 ms**, og den skal **ikke** endre layoutstørrelse (ingen hopp).
- Taleknappen: 96 dp visuell sirkel i en 104 dp trykkflate. Den skal kunne treffes med tommelen uten å se.
- Ingen funksjon er bare tilgjengelig via drag. Kollaps av talemodus har både en dragbar håndtak **og** en chevron-knapp.

### 10.3 Skjermleser (TalkBack)

- Hver fase er en `liveRegion = Polite` med den norske faseteksten. **Men:** kommer to faser innenfor 700 ms, annonseres bare den siste — ellers blir skjermleseren en stotrende oppleser.
- Annonser aldri amplitude, rotasjon eller posisjon i kø mer enn én gang.
- Leseorden: **status → fasenavn → transkripsjon → handlinger**. Innholdet før knappene.
- Sammenslåtte rader: én fokusflate per rad, med én forståelig beskrivelse («Klokken 08.30, tannlege, Ingrid»), ikke fire separate elementer.
- Alle ikonknapper har `contentDescription` på norsk. Ingen ikonknapp uten.
- Dekorative elementer: `Modifier.clearAndSetSemantics {}`.

### 10.4 Tekstskalering

- Systemets tekststørrelse skal støttes opp til **200 %**.
- **Ingen faste høyder på tekstcontainere.** Ingen `maxLines`-klipping av innhold som brukeren trenger.
- Taleknappen og bunnavigasjonen skal ikke vokse med teksten (de er ikonbaserte), men etikettene under skal kunne brytes til to linjer.
- Bunnsonen måles på nytt ved `fontScale`-endring: `navigationBarsPadding` + innholdshøyde, ikke fast 64 dp.
- Testes på 1.0 / 1.3 / 1.5 / 2.0. Ved 2.0 er 360 dp en *annen* layout, ikke bare større tekst — det er greit, så lenge ingenting klippes.

### 10.5 Annet

- **Språk:** `lang="nb-NO"` for uttale og orddeling. Nynorsk kan velges i Innstillinger, men er ikke i denne leveransen.
- **Bevegelse:** se §8.7.
- **Lyd:** Nimays svar skal alltid ha tekstlig speiling. Captions er **på som standard** og kan slås av. Med captions av, fortsetter opplesningen.
- **Ikke bare farge:** alle statusendringer har tekst + form + evt. glyfe (§8.3).
- **Kognitiv belastning:** tekst er `body/l` med 1,63 linjehøyde i stedet for 1,4. Det ser «luftigere» ut og er lettere for barn og for en partner som ikke er teknisk.
- **Sikkerhetsmerking:** assistentens svar er alltid merket som assistentens, aldri som en persons. En fast mikrotekst står i chatten og i talemodus: «Nimay kan ta feil. Sjekk viktige opplysninger.»

---

## 11. Komponentkontrakter

Kort, fordi dette er det implementeringen måles mot.

### 11.1 Taleknapp (primærhandling)

- Sirkel, **96 dp**, `rav` fylling, `rav/på`-ikon.
- Tilstander: hvile (mikrofon) / lytter (mikrofon + pulsering i ringens opasitet) / snakker (**stopp**-kvadrat, ikke mikrofon — brukeren skal se at trykket avbryter) / utilgjengelig (`n-800` flate, `n-400` ikon, deaktivert).
- Trykkflate 104 dp. Alltid innenfor tommelsonen, aldri under bunnavigasjonen.
- Tekst under: «Trykk for å snakke» / «Trykk for å avbryte».
- Ved `redusert bevegelse`: ingen pulsering, bare farge.

### 11.2 Faseindikator

- 196 dp sone. Ring 2 dp, amplitude-ring 132 dp base, maks 148 dp utslag.
- **Aldri** mer enn 5 lydbarer. Barer er 3 dp brede, `radius/full`.
- Under: fasetekst `title/s` i fasens farge. Over: ingenting.
- Kontrakt: komponenten tar `Phase` + `amplitude: Float` og har **ingen egen timer**. All tidsstyring ligger i runtime-laget.

### 11.3 Listrad (daglinjen)

- Høyde min. 56 dp, ingen ramme, `kant/hårfin` over.
- Venstre: tid i `label/s` `tabular-nums` i `tekst/tertiær`, 44 dp bred kolonne.
- Høyre: glyfe 20 dp, tittel `body/m` `tekst/primær`, meta `label/s` `tekst/tertiær`.
- Full rad er trykkflaten. Ingen egen chevron.
- Fullført: tittel i `tekst/tertiær` med gjennomstreking, glyfe bytter til avkrysset.

### 11.4 Bunnark / talemodusflate

- `radius/l` øverst, `flate/1`, `elev/2`, håndtak 32×4 dp.
- Kan kollapses til en pille på 56 dp som fortsatt viser fase og kan gjenåpnes. **Kollaps avslutter ikke samtalen** (Perplexity-lærdommen: det signaliserer at samtalen er verdt noe).
- Talemodus er et *lag over Hjem*, ikke en femte destinasjon. Samtalen er den samme flaten som chatten.

### 11.5 Merke (chip)

- `label/s`, `radius/xs`, høyde 28 dp, trykkflate utvidet til 48 dp.
- To varianter: nøytral (`n-900` + `kant/hårfin`) og valgt (`rav/dempet` + `rav` tekst + 1 dp `rav` kant). **Valgt markeres med mer enn farge:** en 1 dp kant i tillegg.

### 11.6 Inndatafelt / composer

- `flate/2`, `radius/s`, `kant/felt` 1 dp (essensiell kant, §4.2).
- Fokus: `kant/felt` byttes til `rav`, pluss 2 dp `fokusring` med 2 dp luft.
- Feil: `leire` kant + feiltekst `label/s` i `leire` **under** feltet, knyttet med `semantics`.
- Høyde vokser med innhold til maks 5 linjer, deretter scroller feltet.
- **Tastatur:** `KeyboardType.Text`, `imeAction = Send`, autokorrektur **på** (familien skriver norsk uten å ville rette hver setning), og `imePadding()` på hele skjermen. Når tastaturet åpnes skal historikken beholde leseposisjonen — ikke hoppe til bunn med mindre brukeren allerede sto i bunnen. Hjulpet av `BringIntoViewRequester`, ikke av et fast scroll-til-bunn.
- Send-knappen er **deaktivert** når feltet er tomt (vist i mockupen), og bytter til `rav` når det er innhold.

### 11.7 Rulleflater

- Innhold som ruller skal ha `padding-bottom` lik høyden på bunnbryggen/bunnsonen, slik at **siste rad aldri blir stående under en fast flate eller en fade**.
- Falmingen nederst på en rulleflate er et hint om at det finnes mer — den skal forsvinne når brukeren har nådd bunnen.
- Ingen `animateContentSize()` på rader som legges til eller fjernes. De vises ferdige.

### 11.8 Verktøykall (kompakt)

- Én rad, `flate/2`, `radius/xs`, 40 dp høyde.
- `verktøy.hent` i `mono/m` 12 sp + argument i `label/s` + tilstandsikon.
- Tilstander: `kjører` (fjord, roterende bue 16 dp) / `ferdig` (avkrysset, `n-400`) / `feilet` (leire, brutt sirkel).
- **Aldri utvidet som standard.** Trykk for å se rådata. Resultatet er aldri skjult, men aldri i veien.

---

## 12. Tilstander som må finnes på hver skjerm

| Tilstand | Krav |
|---|---|
| **Tom** | Si *hvorfor* det er tomt og hva neste steg er. Ikke en illustrasjon. |
| **Laster** | Skjelett i riktig høyde — ikke en spinner som flytter layout når innholdet kommer. |
| **Feil** | Hva som skjedde + hva brukeren kan gjøre + én handling. Aldri bare en kode. |
| **Offline** | Er en *modus*, ikke en feil. Nøytral farge, ett diskret merke, appen fungerer. |
| **Mangler tillatelse** | Forklar hva som mangler, hvorfor Nimay trenger det, og gi én knapp som åpner riktig systeminnstilling. Aldri se ut som en krasj. |
| **Delvis feil** | Noe virket, noe ikke. Vær eksplisitt om hva som faktisk ble gjort. |
| **Venter i kø** | Posisjon + årsak. Ingen linje. |
| **Deaktivert** | Synlig, forklart, med årsak. Aldri skjult handling. |

---

## 13. Implementeringsnotater (Compose) — forslag, ikke levert kode

Se Appendix A for tokenstruktur. Prinsipper:

1. **To temaer, én sannhet.** `NimayDarkColorScheme` og `NimayLightColorScheme` bygges fra samme semantiske tokenliste. Ingen skjerm får vite hvilken modus den er i.
2. **Bevegelse som egen `MotionScheme`**, ikke spredt `tween(...)` i komponentene. Nimays fire kurver og seks varigheter skal være de eneste.
3. **`dynamicColor = false`.** Identitet over tilpasning.
4. **Edge-to-edge med `enableEdgeToEdge()`**, og `WindowInsets` håndteres eksplisitt per sone (§5.3). Ingen fast `padding(16.dp)` for statuslinjen.
5. **Fasetilstand som én `sealed interface AssistantPhase`** — ikke en `enum` + boolske flagg. Hver fase bærer sitt eget datagrunnlag (f.eks. `Queued(position, total)`, `LoadingModel(bytesDone, bytesTotal)`). Da kan en fase uten data ikke tegnes med falsk fremdrift — det er typesystemet som håndhever §8.4.
6. **Amplitude kommer inn som `Float` fra lydlaget**, aldri fra en animasjonsloop i UI. Når ingen lyd finnes, er amplituden 0 og ringen står stille.
7. **`baselineProfile`** for de tre første skjermene: en talemodus som hakker i åpningen ødelegger premium-følelsen mer enn noen fargefeil.
8. **Ingen `Modifier.animateContentSize()` på tekstcontainere.** Se §8.5.

---

## 14. Åpne spørsmål før godkjenning

1. **Godkjennes Fraunces som overskriftserif?** Det er det mest gjenkjennelige valget i hele systemet, og det som lettest blir «feil» for enkelte smaker. Alternativ: bytt til en roligere serif og behold alt annet.
2. **Godkjennes 20 dp skjermkant** framfor Material-standardens 16 dp?
3. **Godkjennes `kant/felt` på `#786C5B`** — altså en *synligere* feltkant enn vanlig mørk design? Det er et bevisst tilgjengelighetsvalg som koster litt eleganse.
4. **Skal stemmen ha navn?** Forslaget er *Nora* (rolig, standard), *Emil* (leken), *Saga* (lese/bok). Navnene er identitet, men de binder oss også.
5. **Skal talemodus kunne kollapses** (Perplexity-mønsteret) i v1, eller er det for mye for familien?

Se `BEGRUNNELSE.md` for hva som må testes på ekte Android-enhet før noe av dette låses.

---

## Appendix A — Foreslått tokenstruktur (ikke levert, ikke kompilert)

```kotlin
// KONSEPT. Ikke produktkode. Ikke kompilert.
object NimayColors {
    // Nøytral (mørk, primær)
    val n1000 = Color(0xFF0E0D0B); val n950 = Color(0xFF14120F)
    val n900  = Color(0xFF1A1714); val n850 = Color(0xFF221E1A)
    val n800  = Color(0xFF2B2621); val n700 = Color(0xFF3D342B)
    val n600  = Color(0xFF786C5B); val n550 = Color(0xFF6E655A)
    val n400  = Color(0xFF948A7C); val n300 = Color(0xFFB5AB9D)
    val n100  = Color(0xFFF2EDE6)

    // Meningsbærende
    val rav        = Color(0xFFD9A566)
    val ravTrykket = Color(0xFFC2904F)
    val ravPaa     = Color(0xFF1A1206)
    val ravDempet  = Color(0xFF2A2118)
    val fjord      = Color(0xFF8FB0AA)
    val fjordDempet= Color(0xFF1B2422)
    val leire      = Color(0xFFD9887B)
    val leireDempet= Color(0xFF2A1C19)
    val noytral    = Color(0xFF9C9285)
    val fokusring  = Color(0xFFF5E6CF)
}

object NimaySpace { const val x2=2; const val x4=4; const val x8=8; const val x12=12
    const val x16=16; const val gutter=20; const val x24=24; const val x32=32
    const val x48=48; const val x64=64 }

object NimayRadius { const val xs=6.dp; const val s=10.dp; const val m=14.dp
    const val l=20.dp; val full = Dp.Unspecified /* RoundedCornerShape(50) */ }

object NimayMotion {
    const val instant = 90; const val quick = 160; const val base = 240
    const val slow = 360; const val breath = 3200; const val spin = 2400
    val standard = CubicBezierEasing(0.2f, 0f, 0f, 1f)
    val enter    = CubicBezierEasing(0.05f, 0.7f, 0.1f, 1f)
    val calm     = CubicBezierEasing(0.37f, 0f, 0.28f, 1f)
    val exit     = CubicBezierEasing(0.3f, 0f, 1f, 1f)
}
```

---

## Appendix B — Kilder for retningsvalgene

- Konkurrentanalyse og overføringsliste: `research/04-android-offline-og-ui.md`, Oppgave D (§D.1–D.5), inkludert anti-mønstrene.
- Plattform-, ytelses- og offline-forutsetninger: samme dokument, Oppgave A–C. Spesielt §B.9.2 («lat byttet være usynlig») og §B.7.5 (batteribudsjett) — det er derfor hviletilstanden er helt statisk.
- Verktøyets egne anbefalinger: `design_recommend` foreslo AI-lilla `#7C3AED`, Inter og «Exaggerated Minimalism». Lilla og Inter er forkastet med begrunnelse i §2.4; forslagene om kompakt visualisering, navngitt designspråk og haptikk er beholdt.
- UX-krav (8-punkts rytme, kontrast, tilstander, trykkflater, redusert bevegelse): `commercial-ui-ux` og `ui-ux-pro-max` sine regelsett.
