# Patchliste for v0.7.0

**Dato:** 29. november 2026
**Status:** Gjennomgang før bygging. Ingenting er bygget ennå.
**Formål:** Alt vi har blitt enige om, samlet på ett sted, med målbare krav.

---

## 0. Om «hmmm, jaaa, la meg tenke» – det du spurte om

Nei, det var ikke det jeg mente med setningsvis syntese. Det er to forskjellige ting, og vi bør ha **begge**:

| | Setningsvis syntese (streaming) | Tenkelyder (fillers) |
|---|---|---|
| Hva det gjør | Fjerner faktisk ventetid | **Skjuler** den ventetiden som er igjen |
| Hvordan det føles | Svaret kommer raskere | Stillheten føles ikke som en pause |
| Grense | Kan ikke fjerne tid språkmodellen trenger | Overdrives det, føles det falskt |

ChatGPT gjør begge: de strømmer svaret, og når modellen bruker tid, sier de «hmm» eller «la meg tenke» – akkurat det du la merke til. Det er juks, men det er **godt** juks, fordi stillhet er det som får en samtale til å føles død.

**Slik gjør vi det:**

1. Ved oppstart lager vi **åtte korte klipp med Nimays egen stemme** og cacher dem: «Hmm», «Ja», «Ja, la meg se», «La meg tenke», «Ja, det kan være», «Mm, akkurat», «Et øyeblikk», «Ja, det var lurt».
2. Når du er ferdig med å snakke, venter vi **650 ms**. Har ikke språkmodellen begynt å svare da, spiller vi ett klipp mens hun tenker.
3. Når det ekte svaret kommer, klippes tenkelyden av – den skal aldri snakke i munnen på seg selv.
4. **Aldri** ved raske kommandoer («legg melk på handlelisten» svarer på 0 ms i dag) og **aldri** to ganger på rad med samme klipp.
5. Maks **ett** klipp per tur. Det er bedre å være stille enn å høres ut som en maskin.

---

## 1. Tale-modus v2

| ID | Tiltak | Krav for at det er godkjent |
|---|---|---|
| V1 | Stillhetsterskel 0,9 → **1,5 s** | Målt i loggen som `slutt_lytting_ms` |
| V2 | **Nølingsvent**: slutter teksten med «eh», «hmm», «altså», «liksom», «ikke sant», «og», «men», «så» → vent 1,5 s ekstra | Test med «jeg skal … eh …» skal ikke gi svar før du fortsetter |
| V3 | **Skjermen holdes våken** i samtalen | Skjermen skal ikke slukne i 60 s samtale |
| V4 | **Tenkelyder** (8 klipp, 650 ms terskel, maks 1 per tur) | Hørbar forskjell på en tur med 3 s LLM-tid |
| V5 | **Backchannel-toleranse**: «mm», «ja», «åja» avbryter ikke | Si «mm» mens hun snakker – hun skal fortsette |
| V6 | **Push-to-talk** som valg | Hold inne = snakk, slipp = svar |
| V7 | **Egen avbrytelse**: snakk mens hun snakker → hun stopper innen 300 ms | Målt i loggen som `avbrutt: true` |

---

## 2. Fart: streaming hele veien

| ID | Tiltak | Krav |
|---|---|---|
| S1 | LLM → setningsdeler → TTS per setning → avspilling | Første lyd innen **1,2 s** etter at du er ferdig |
| S2 | Mål og logg hvert ledd | `stt_ms`, `llm_forste_token_ms`, `tts_forste_lyd_ms` i `turns.jsonl` |
| S3 | Latensvarsel | Tur over 6 s flagges i loggen |

I dag: hele svaret lages først, så første lyd kommer etter 4–5 s på et middels svar.

---

## 3. Logg, statistikk og rådata

| ID | Tiltak | Krav |
|---|---|---|
| L1 | `data/turns.jsonl` på tjeneren, én linje per tur | Inneholder tekst, svar, verktøy, alle tider |
| L2 | **Diagnostikk**-skjerm i appen | Siste 50 turer, tellere, median og p90 latens |
| L3 | **Del logg** | Eksporterer JSON (+ lyd hvis valgt) via Androids deling |
| L4 | **Lydklipp**: siste 10 turer beholdes lokalt, kan slettes med én knapp | Av som standard, skrus på i Diagnostikk |
| L5 | Slett alt | Fjerner logg og lyd fra telefonen og tjeneren |

**Personvern:** loggen inneholder det familien sier. Den ligger lokalt, roteres ved 2 MB, og sendes aldri noe sted uten at du trykker «del».

---

## 4. Appen skal være ekte, ikke demo

Jeg går gjennom **hver** skjerm og hver knapp. Ingenting skal se klikkbart ut uten å gjøre noe.

| ID | Sted | I dag | Skal bli |
|---|---|---|---|
| A1 | Hjem → «Legg til» | Tekst uten handling | Legger vare til på handlelisten via API |
| A2 | Hjem → avkrysning | Bare lokalt i minnet | Lagres på tjeneren, overlever omstart |
| A3 | Hjem → slette vare | Finnes ikke | Sveip eller langt trykk → fjern |
| A4 | Innstillinger → «Modell: Ikke valgt i fase 2» | Plassholder | Viser faktisk modell, kan byttes mellom installerte |
| A5 | Innstillinger → Familie | Bare et tall | Liste over familiemedlemmer, rolle, og «legg til» |
| A6 | Innstillinger → Integrasjoner | «3 av 5», uten innhold | Ekte status: hva er koblet til, hva mangler |
| A7 | Innstillinger → Haptikk | `onToggleHaptics = {}` – gjør ingenting | Virker og huskes |
| A8 | Innstillinger → «Ekkokansellering: Ikke målt» | Passiv tekst | Knapp «Mål nå» som faktisk måler |
| A9 | Samtaler → «Tøm» | Sletter listen | Spør først, og sletter også på tjeneren hvis valgt |
| A10 | Alle skjermer | — | Ingen døde knapper; er noe ikke bygget, står det ærlig «kommer» og er ikke klikkbart |

---

## 5. Utseende: temaer og enkelhet

| ID | Tiltak | Detalj |
|---|---|---|
| T1 | **Fem temaer** | **Natt** (dagens mørke, rav), **Dag** (lys, varm off-white), **Skog** (dyp grønn), **Hav** (mørk blå), **Kontrast** (svart/hvitt, stor tekst) |
| T2 | **Tekststørrelse** | Liten / Standard / Stor – påvirker hele appen |
| T3 | **Enkel modus** | Større knapper, færre valg, tydeligere tekst – for barn og for de som vil ha det enkelt |
| T4 | Tema følger systemet | «Auto» som standard: mørk om kvelden, lys om dagen |
| T5 | Umiddelbar forhåndsvisning | Bytte av tema vises med én gang, uten omstart |

**Fargeforslag** (aksentfarge per tema, samme nøytrale base):

| Tema | Bakgrunn | Aksent |
|---|---|---|
| Natt | `#141210` | `#D9A566` (rav – dagens) |
| Dag | `#FAF7F2` | `#A8703A` |
| Skog | `#0F1512` | `#8FB0AA` (dagens sekundærfarge) |
| Hav | `#0D1219` | `#7FA6C9` |
| Kontrast | `#000000` | `#FFD166` |

---

## 6. Intuitivt for små og store

| ID | Tiltak |
|---|---|
| U1 | Trykkflater på minst 48 dp overalt |
| U2 | Én handling per skjerm: hjem = snakk eller skriv, ikke mer |
| U3 | Klartekst i stedet for fagspråk: «Snakk med Nimay», ikke «Talemodus» |
| U4 | Firestegs introduksjon ved første oppstart (hei → pare → test → ferdig) |
| U5 | Tydelig feilmelding med hva du skal gjøre, aldri bare en kode |
| U6 | Barnemodus: enklere ord, kortere svar, ingen innstillinger synlig |

---

## 7. UI for tale – ChatGPT-lignende

Tale blir en **modus i samtaleskjermen**, ikke egen skjerm (slik ChatGPT gjorde i 2026).

```
┌─────────────────────────────┐
│  ‹  Nimay           🔊  ⋯   │
│                             │
│   (samtalen som tekst)      │
│                             │
│  ┌───────────────────────┐  │
│  │   ●  Lytter …         │  │  ← pulserende, reagerer på nivå
│  │   «legg melk på ...»  │  │  ← det du sa, ordrett
│  └───────────────────────┘  │
│     [mikrofon av] [avslutt] │
└─────────────────────────────┘
```

- Status: **Lytter → Hører deg → Tenker → Snakker**, med farge per tilstand.
- Puls reagerer på mikrofonnivå når hun lytter, på avspilling når hun snakker.
- Teksting av det du sa, og av svaret mens det leses.
- Ett trykk på flaten mens hun snakker = avbryt og lytt.
- Mikrofon av = demp uten å avslutte.

---

## 8. Rekkefølge

| # | Bolk | Hvorfor |
|---|---|---|
| 1 | V1–V3 (terskel, nøling, skjerm) | Mest plagsomt, minst arbeid |
| 2 | L1–L3 (logg og statistikk) | Gjør resten målbart |
| 3 | A1–A3 (hjem-skjermen ekte) | Førsteinntrykket av «demo» |
| 4 | V4 (tenkelyder) + S1 (streaming) | Opplevelsen av fart |
| 5 | T1–T3 (temaer, tekststørrelse, enkel modus) | Synlig og etterlengtet |
| 6 | A4–A10 (resten av innstillingene) | Ryddighet |
| 7 | V5–V7, U1–U6, tale-UI | Finpuss |

---

## 9. Utenfor denne releasen

Disse ligger fast i planen, men tar for lang tid å blande inn nå:

- Windows-installatøren (`.iss` er skrevet, mangler setup-script og kompilering)
- Tailscale-veiviser
- Hukommelse over tid og proaktivitet
- Ekte kalenderintegrasjon

---

## 10. Godkjenning

Jeg har bestemt følgende på dine vegne, si fra hvis du er uenig:

1. **Lydklipp:** siste 10 turer beholdes, men **av som standard**.
2. **Tale-UI:** inne i samtaleskjermen, ikke egen fullskjerm.
3. **Push-to-talk:** kommer som ekstra valg ved siden av automatisk lytting.
