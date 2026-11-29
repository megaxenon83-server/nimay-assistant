# Nimay – Fase 2: VoxCPM2 videre, streaming, Auth og Android

**Dato:** 29. november 2026
**Status:** VoxCPM2 er eneste stemme. ZONOS3 er forkastet etter brukerens lyttetest.
**Endring fra fase 1C:** ZONOS3 hadde tydelig amerikansk aksent på norsk og oppfyller ikke kvalitetskravene. Alt arbeid på den er stoppet, og stemmekvaliteten går foran hastighet.

---

## 1. Sammendrag

1. **ZONOS3 er ute.** Brukeren hørte amerikansk aksent. Det er en diskvalifiserende feil som ikke kan fikses med innstillinger – modellen har ikke norsk fonologi, bare norsk språkliste. Den er ikke brukt videre.
2. **Streaming virker, og er målt:** første lydbit kommer etter **0,39 s** gjennom API-et (0,50 s direkte fra modellen), og hele svaret kommer i **242 biter** over 10,9 s. Android kan spille mens den mottar.
3. **Streaming koster hastighet:** RTF går fra 0,88 (ikke-streamende) til **1,14–2,5** (streamende). Det er en reell avveining: rask start, tregere fullføring.
4. **Adaptiv buffering hjelper bare når RTF ≤ 1.** Ved RTF 0,4 og 0,8 gir 250 ms buffer **0 hull**. Ved RTF 1,2 gir både fast og adaptiv buffer over 100 hull – ingen bufferstørrelse kan kompensere for at genereringen er langsommere enn avspillingen.
5. **Auth og isolasjon er implementert og testet.** Uten token: 401. Barn ser ikke foreldrenes private stemmer, kan ikke bruke dem (403) og ikke slette dem (403). Barn kan lage egne.
6. **Stemmeidentiteten overlever omstart: likhet 1,000** målt med MFCC-cosinus mot lagret referanse, etter full restart av tjeneren.
7. **Latter: instruks i parentes er den beste metoden.** «(laughing softly) Haha …» ga 6 energipuff på 3 sekunder (2,0/s), mot 2 for ren tekst og **0** for «laughing warmly» i stemmebeskrivelsen.

---

## 2. ZONOS3 – avvist, og hvorfor det er riktig

| Observasjon | Betydning |
|---|---|
| Brukeren hørte amerikansk aksent | Diskvalifiserende. Aksent er ikke en parameter |
| WER 8,4–11,2 % på norsk | Måler forståelighet, ikke aksent – derfor fanget ikke målingene det |
| Speaker-cosinus 0,83 | Måler hvem som snakker, ikke hvordan |

**Lærdom for måleopplegget:** WER og speaker-likhet fanget ikke aksenten. Det gjorde bare et menneske som lyttet. Det bekrefter kravet om at stemmevalg skal avgjøres av ører, ikke av tall.

---

## 3. Ekte lydstreaming

### 3.1 Hva som er bygget

| Lag | Endring |
|---|---|
| `nimay/tts.py` | `VoxCPMEngine._raw_stream()` bruker VoxCPM2s `generate_streaming()` |
| `nimay/streaming.py` | `stream_synthesize()` gir `AudioChunk` per bit, med markering av første/siste i setningen |
| `nimay/voice_server.py` | `POST /api/speak/stream` → `StreamingResponse` med rå PCM (s16le, mono) og `X-Sample-Rate` |

### 3.2 Målt

| Måling | Verdi |
|---|---|
| TTFB direkte fra modellen | **0,50 s** (median, 2 kjøringer) |
| TTFB gjennom API | **0,39 s** |
| Biter per svar | 61 (modell) / 242 (API, 4 KB-blokker) |
| Total tid, 9,6 s lyd | 10,9 s (API) |
| RTF, streaming | **1,14** (API) / 2,4–2,5 (rå modell) |
| Største hull mellom biter | 558–612 ms |

**Hullene på ~600 ms er viktige:** de betyr at selv om første lyd kommer etter 0,4 s, kommer neste bit for sent til å spille sammenhengende uten buffer. Det er derfor adaptiv buffering er nødvendig – og derfor RTF fortsatt er flaskehalsen.

---

## 4. Adaptiv buffering

### 4.1 Algoritmen

`AdaptivePlayer` i `nimay/realtime.py`:
- Starter med **250 ms** forhåndsbuffer (lav latens).
- Ved hvert hull økes målet med **120 ms** (maks 2000 ms).
- Etter 8 s uten hull reduseres målet med 10 % (ned mot 150 ms).

### 4.2 Målt

| RTF | Fast buffer (250 ms) | Adaptiv | Adaptivt mål |
|---|---|---|---|
| 0,4 | 0 hull | **0 hull** | 250 ms |
| 0,8 | 0 hull | **0 hull** | 250 ms |
| 1,2 | **115 hull** | **109 hull** | 1353 ms |

**Konklusjon:** adaptiv buffering løser *jitter*, ikke *underskudd*. Når genereringen er langsommere enn avspillingen (RTF > 1), hjelper det ikke å bufre mer – det bare utsetter problemet. For VoxCPM2 i streaming-modus (RTF 1,14–2,5) må svaret enten:
- genereres ferdig før avspilling (høy latens), eller
- deles i korte setninger som hver er ferdige før de startes (vår `stream_synthesize` gjør dette), eller
- kjøres på raskere maskinvare.

Ved RTF ≤ 0,8 er 250 ms nok, og det er der vi vil være.

---

## 5. Stemmeprofiler: referanselyd, seed og modellversjon

| Felt | Lagres |
|---|---|
| Beskrivelse | Ja (engelsk prompt) |
| Seed | Ja |
| Modellversjon | Ja (`openbmb/VoxCPM2@7936080b-bf16`) |
| Referanselyd | Ja (`voices/<id>/reference.wav`), lages ved profilopprettelse |
| Eier | Ja (familiemedlem) |

### Verifisert identitet etter omstart

| Steg | Likhet (MFCC-cosinus) |
|---|---|
| Første verifisering (referanse opprettet) | 1,000 |
| **Etter full restart av tjeneren** | **1,000** |

Stemmen er deterministisk gitt beskrivelse + seed. Det betyr at en profil kan gjenskapes selv om lydfilen skulle bli borte – beskrivelsen er identiteten.

**Forbehold:** dette er målt for VoxCPM2 i samme versjon. Ved en modelloppdatering vil likheten falle, og da må profilen verifiseres på nytt. `/api/voices/{id}/verify` gjør nettopp det, og returnerer `identisk` / `nær` / `avvik`.

---

## 6. Autentisering og isolasjon

### 6.1 Modell

| Rolle | Ser | Kan lage | Kan slette |
|---|---|---|---|
| `admin` (eier) | alle | alle | alle |
| `member` (partner) | egne + delte | egne | egne |
| `barn` | egne + delte | egne | egne |

Token: 32 byte tilfeldig, lagres som SHA-256. PIN lagres som SHA-256 med salt. Ingen klartekst på disk.

### 6.2 Testet

| Test | Resultat |
|---|---|
| `GET /api/voices` uten token | **401** |
| `POST /api/login` med feil PIN | **401** |
| Barn ser foreldrenes private stemme | **Nei** (10 delte, ikke den private) |
| Barn bruker foreldrenes stemme | **403** |
| Barn sletter foreldrenes stemme | **403** |
| Barn lager egen stemme | **200** ✅ |
| Partner ser foreldrenes private | **Nei** |
| Eier ser alt | **Ja** (admin) |

**Første oppstart:** tjeneren genererer en eier-PIN og skriver den til konsollet én gang. PIN-en lagres ikke i klartekst.

---

## 7. Latter og følelsesmessige uttrykk

Fire strategier, samme stemme og samme replikk:

| Variant | Hvordan | Varighet | Energipuff | Puff/s | Dynamikk |
|---|---|---|---|---|---|
| 01 ren tekst | «Haha, nei …» | 3,5 s | 2 | 0,6 | 45,9 dB |
| 02 beskrivelse | «laughing warmly» i stemmebeskrivelsen | 2,2 s | **0** | 0,0 | 28,3 dB |
| 03 instruks | «(laughing softly) Haha …» | 3,0 s | **6** | **2,0** | 37,7 dB |
| 04 lang latter | «Hahaha! Nei, nei, nei …» + «laughing out loud» | 11,1 s | 12 | 1,1 | 41,7 dB |

**Funn:** latter må instrueres *i teksten*, ikke i stemmebeskrivelsen. Beskrivelsen «laughing warmly» ga **null** energipuff – den endret klangfarge, ikke atferd. Parentesinstruksen ga den mest latterlignende rytmen (2 puff per sekund).

Dette er en akustisk tilnærming, ikke en lyttetest. Om det høres ut som latter gjenstår å avgjøre – men vi har nå en metode som gir struktur, og tre som ikke gjør det.

Lyden ligger i [`samples/laughter/`](../samples/laughter/).

---

## 8. Fullstendig responstid

| Komponent | Målt | Merknad |
|---|---|---|
| VAD-forsinkelse | 650 ms | Stillhetsterskel – kan senkes til 400 ms med mer falske avbrudd |
| STT | ~1,0 s | nb-whisper-large, 7,8 s lyd |
| Hukommelse | ikke bygget | – |
| Kø | ikke bygget | – |
| LLM TTFT | 0,19 s | gemma3:4b varm |
| TTS TTFB | **0,39 s** | streaming gjennom API |
| Lydbuffering | 250 ms | adaptiv, startverdi |
| Nettverk (LAN) | 1–3 ms | – |
| **Sum til første hørbare lyd** | **~2,4 s** | med VAD-forsinkelse inkludert |

Det er fortsatt over målet på 500–1000 ms, og VAD + STT står for 1,65 s av det. Neste steg er streaming-STT og kortere VAD-vindu.

---

## 9. Android og premium UI

Egen arbeidsstrøm er i gang: Compose-prosjekt i `android/`, med design-tokens fra `docs/design/DESIGN.md`, skjermene Hjem, Talemodus og Innstillinger, og en klient mot Voice Studio-API-et. Status og skjermbilder rapporteres separat når bygget er ferdig – ingenting er erklært ferdig før det kompilerer og kjører på emulatoren.

---

## 10. Q8 GGUF og GPU-optimalisering

Egen arbeidsstrøm tester VoxCPM2 Q8 GGUF med Vulkan på B580. Resultatene legges i `research/08-voxcpm2-q8-gguf.md`. Ingenting rapporteres som målt før det er målt.

---

## 11. Gjenstår

| Punkt | Status |
|---|---|
| Q8 GGUF på B580 | Pågår |
| Android-app som kompilerer og kjører | Pågår |
| Streaming i samtaledemoen (ikke bare API) | Ikke integrert |
| Latter som høres naturlig ut | Ikke verifisert – metode funnet |
| Hukommelse, kø, proaktive varsler | Ikke bygget |
| Fysisk avbrytelse på Android | Ikke testet |
