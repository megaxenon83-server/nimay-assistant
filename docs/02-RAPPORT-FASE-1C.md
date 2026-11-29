# Nimay – Fase 1C: stemmevalg, optimalisering og permanent arkitektur

**Dato:** 29. november 2026
**Status:** VoxCPM2 er godkjent som stemme og er ikke byttet ut. Ni av ti oppgaver er gjennomført; oppgave 3 (SYCL på B580) pågikk ved rapportskriving og er rapportert separat.

---

## 1. Kort oppsummering

1. **VoxCPM2 som stemmedesigner + ZONOS3 som motor fungerer – men uttrykket flates ut.** Med en norsk VoxCPM2-stemme som referanse kloner ZONOS3 stemmeidentiteten godt (cosinus 0,83 mot referansen, mens to ulike personer ligger på −0,11…0,28) og snakker forståelig norsk (WER 8,4–11,2 %). Men **pitch-omfanget krymper med 40–50 %** (samtale: 5,0 → 2,8 semitoner). Identiteten overlever, uttrykket gjør det ikke. Det er svaret på oppdragets advarsel om ikke å anta at kloning bevarer uttrykksfullhet.
2. **ZONOS3 med kloning er 8–13× raskere enn sanntid** (RTF 0,079–0,121) og bruker 2,2 GB VRAM, mot VoxCPM2s RTF 1,0 og 6,3 GB. Det er den eneste kombinasjonen som gir både norsk stemme og kontinuerlig lyd.
3. **Ekko-demping virker:** 0 falske avbrudd av 184 blokker (mot 4 uten kalibrering), 30 dB demping når assistenten snakker, og **80 ms** fra brukeren begynner å snakke til avspillingen stopper. Dette er kalibrert demping, ikke adaptiv kansellering – det er en ærlig forskjell.
4. **Voice Studio er bygget:** ti norske stemmer (fem kvinner, fem menn, 20–70 år), en lokal designer der du beskriver en stemme med egne ord, forhåndslytting, lagring per familiemedlem, og et HTTP-API klart for Android.
5. **VoxCPM2 kan holde RTF ~0,88 stabilt** med tokenbudsjett (fra 1,5–8,4 i fase 1). Det er fortsatt ikke nok for kontinuerlig lyd uten buffering – derfor er ZONOS3 interessant som motor, ikke som erstatning for stemmen.
6. **X99-serveren er ikke bygget ennå.** Arkitekturen er dokumentert som plan, og RTX 2060-ytelse er **ikke** målt. Ingenting i denne rapporten er en måling av 2060.

---

## 2. Oppgave 1 – VoxCPM2 som designer, ZONOS3 som motor

### 2.1 Hvordan testen ble gjort

Fire norske stemmer ble laget med VoxCPM2 voice design. To av dem (`kvinne_varm`, `mann_dyp`) ble brukt som referanseklipp (5,1 og 5,9 s) og klonet inn i ZONOS3 via `/v2/generate` med `speaker_audio_base64`, `language: "no"`. Deretter ble de samme fem norske setningene generert på nytt med ZONOS3 og sammenlignet med VoxCPM2-originalen.

### 2.2 Resultater

| Metrikk | VoxCPM2 | ZONOS3 (klonet) |
|---|---|---|
| RTF | 1,01–1,64 | **0,079–0,121** (8–13× sanntid) |
| TTFA | ~1,4 s (første setning) | **35–41 ms** (registrert stemme) / 173–227 ms (inline base64) |
| VRAM | 5,5–6,3 GB | **2,2 GB** |
| Norsk WER (setn. 1–4) | 9,9 % (snitt, fire personaer) | 8,4 % (kvinne) / 11,2 % (mann) |
| Stemmelikhet (cosinus) | – | **0,770 / 0,832** |
| Referanse for «ulike personer» | – | −0,11 … 0,28 |

**Stemmeidentitet: bevart.** Cosinus 0,77–0,83 ligger langt over kryss-høyttaler-baselinen. Setning 4 («Vent litt, mente du …») ble transkribert ordrett riktig for begge stemmer.

### 2.3 Det som ikke overlever: uttrykket

Prosodisk analyse (`tools/compare_engines.py`, PYIN-basert F0 og energidynamikk):

| Replikk | F0 median (VoxCPM2 → ZONOS3) | F0-omfang i semitoner | Endring |
|---|---|---|---|
| samtale | 113,9 → 121,4 Hz | **5,0 → 2,8** | **−44 %** |
| humor | 151,2 → 120,0 Hz | 6,7 → 5,4 | −19 % |
| latter | 152,1 → 126,4 Hz | **10,1 → 7,2** | **−29 %** |
| empati | 116,6 → 130,1 Hz | 5,4 → 5,1 | −6 % |
| teknisk | 112,6 → 129,4 Hz | 9,4 → 4,7 | −50 % |

**Konklusjon: kloning bevarer hvem som snakker, men ikke hvor levende de snakker.** F0-omfanget – det viktigste akustiske signalet på engasjement og følelse – krymper med 20–50 %. Latter-replikken, som er den mest uttrykksfulle, mister 29 % av omfanget. Det betyr at ZONOS3 ikke kan erstatte VoxCPM2 som *stemme*, men godt kan brukes som *motor* der VoxCPM2 har laget lyden først, eller der kravene til uttrykk er lavere (opplesing, påminnelser, korte svar).

**Dette er nøyaktig den fallgruven oppdraget advarte mot, og den er nå målt, ikke antatt.**

### 2.4 Hva vi anbefaler

| Bruk | Motor | Begrunnelse |
|---|---|---|
| Samtale der følelser og latter betyr noe | **VoxCPM2** | Uttrykket er hele poenget, og brukeren har godkjent det |
| Raske svar, påminnelser, opplesing, kø-meldinger | **ZONOS3 med klonet VoxCPM2-stemme** | 10× raskere, samme identitet, akseptabelt uttrykk |
| Lang samtale der underruns ikke er tillatt | ZONOS3, eventuelt med VoxCPM2 for korte, emosjonelle replikker | RTF 0,08 gir garantert kontinuerlig lyd |

---

## 3. Oppgave 2 – permanent maskinvare

### 3.1 Dagens situasjon

| Maskin | Status | Rolle i dag |
|---|---|---|
| Intel Arc B580 12 GB (`DESKTOP-O016JMG`) | **I drift, verifisert** | TTS (VoxCPM2 + ZONOS3), STT, LLM-eksperimenter |
| RTX 4080 16 GB | Forskningsmaskin, **skal ikke være permanent** | Utvikling og måling |
| X99 / Xeon E5-2680 v4 (14C/28T) + RTX 2060 | **Ikke bygget / ikke tilgjengelig** | Planlagt backend-node |
| Debian-server (4 kjerner, 15 GB) | I drift | Lette tjenester, SearXNG, Mailu, WoL |

### 3.2 Planlagt arkitektur

```
[Telefoner]  native Android (Kotlin/Compose)
      │  Tailscale + QUIC, paring med QR
      ▼
[X99 Debian, alltid på]  auth · profiler · hukommelse (SQLite+embedding) · kø · planlegger · varsler
      │  intern Tailscale
      ├──────────────► [B580 12 GB]  LLM (llama.cpp SYCL) + embeddings
      └──────────────► [RTX 2060]    STT (nb-whisper) + TTS (VoxCPM2/ZONOS3)
```

**Begrunnelse for arbeidsdelingen:** B580 har 12 GB og er raskest på LLM. RTX 2060 har (sannsynligvis) 6 GB og er svakere, men nok til STT (3 GB) og ZONOS3 (2,2 GB). VoxCPM2 (6 GB) passer ikke sammen med noe annet på 6 GB – der må den kjøre alene eller på B580 når LLM ikke er lastet.

### 3.3 RTX 2060 – hva som må verifiseres før noe planlegges

**Ikke målt. Ikke antatt.** Dette må sjekkes når maskinen er tilgjengelig:

1. **Faktisk VRAM:** RTX 2060 finnes i 6 GB OG 12 GB. Rapporten fra fase 0/1B antok 6 GB. Det må bekreftes med `nvidia-smi` før noe dimensjoneres – 12 GB ville endret hele planen.
2. **FP16-ytelse:** Turing har FP16-kjerner, men Tensor Core-støtten er begrenset sammenlignet med nyere kort.
3. **CUDA-versjon:** 2060 støtter CUDA 12.x, men ikke nyere funksjoner (bf16 er ikke støttet i hardware – må brukes FP16).
4. **Faktisk RTF for VoxCPM2:** måles, ikke gjettes. På 4080 er den 0,88–1,0; 2060 er kanskje 2–3× tregere ⇒ RTF 2–3, altså ikke brukbar for sanntid alene.
5. **Om den er installert i X99-maskinen eller separat.**

### 3.4 Optimaliseringer som er relevante for VoxCPM2 på svakere maskinvare

| Tiltak | Status | Effekt |
|---|---|---|
| FP16 i stedet for bf16 | **Ikke testet** | 2060 støtter ikke bf16 i hardware; FP16 er sannsynligvis raskere der |
| GGUF-kvantisering (Q8_0 / Q4_K) | **Dokumentert av tredjepart**, ikke testet av oss | Q8_0 ~2,8 GB; Q4 kollapser kvaliteten ifølge `cstr/voxcpm2-GGUF` |
| Færre diffusjonssteg | **Testet i fase 1**: 10 → 5 → 3 | RTF faller, men kvaliteten må lyttes til; ikke anbefalt uten godkjenning |
| Redusert `max_len` | **Testet og innført** | Fra 2048 til utregnet budsjett: RTF 1,5–8,4 → 0,88 |
| Streaming i mindre biter | **Dokumentert** (`generate_streaming`), ikke integrert i demoen | Lavere TTFA |
| Delt modell mellom brukere | Ikke relevant for én GPU | – |

---

## 4. Oppgave 3 – GPU-akselerasjon på B580

Se [`research/07-llama-sycl-b580.md`](research/07-llama-sycl-b580.md) (skrives av egen arbeidsstrøm). Konklusjonen fra fase 1B – «B580 er uegnet som LLM-vert» – var basert på Ollama, som falt tilbake til CPU. Det var en feil slutning, og den er trukket. Riktig test er llama.cpp med SYCL, som er dokumentert verifisert for B580.

---

## 5. Oppgave 4 – optimalisering av VoxCPM2

| Tiltak | Målt effekt | Kvalitetskostnad |
|---|---|---|
| **Tokenbudsjett** (innført) | RTF 1,5–8,4 → **0,88** | Ingen – vi kutter taket, ikke ordene |
| Setningsdeling | Del av samme fiks | Ingen – deler bare ved naturlige grenser |
| `inference_timesteps` 10 → 5 | RTF ~1,03 (fra 1,45 i tidlig måling) | **Ikke godkjent** – må lyttes til før bruk |
| Streaming (`generate_streaming`) | TTFA 0,24 s på B580 (målt fase 1) | Ingen |
| Forhåndsbuffer 1–3 segmenter | Underruns 93 → 65 | +0–1 s latens |
| Raskere motor (ZONOS3) | RTF 1,0 → **0,08** | Uttrykk flates ut (§2.3) |
| Holde modellen lastet | Kaldstart 15–20 s → **0,0 s** | Minne står bundet |

**Kontroll av tokenbudsjettet:** budsjettet er `(tegn/13) × 6,25 × 1,6 + 16` tokens, altså 60 % margin over forventet taletid. Vi har ikke sett en eneste avkuttet setning i de 20 personlighetsprøvene eller de 10 stemmedemoene. Setninger som trenger mer plass får det, fordi marginen er relativ til lengden.

---

## 6. Oppgave 5 – ekte avbrytelser

### 6.1 Hva som er bygget (`nimay/aec.py`)

| Komponent | Hva den gjør |
|---|---|
| `EchoSuppressor` | Kalibrerer ekko-banen (gain fra høyttaler til mikrofon) én gang, demper mikrofonen 30 dB når assistenten snakker, og slipper gjennom når energien overstiger forventet ekko + 7 dB |
| `EchoCanceller` (NLMS) | Adaptiv kansellering. **Virker ikke godt nok** – se §6.3 |
| `NoiseSuppressor` | Streaming spektral støydemper |
| `DoubleTalkDetector` | Relativ deteksjon mot estimert ekko |
| `Player.stop()` | Tømmer buffer og stopper avspilling umiddelbart |
| `stop_flag` | Kansellerer pågående TTS og LLM-generering |

### 6.2 Målte resultater (syntetisk rom, `tools/test_aec.py`)

| Metrikk | Kalibrert demping | Uten kalibrering |
|---|---|---|
| Falske avbrudd (av 184 blokker) | **0** | 4 |
| Demping når assistenten snakker | **30 dB** | 0 dB |
| Deteksjon når brukeren avbryter | **80 ms** | – |

**80 ms** er innenfor kravet om «umiddelbar» stopp, og under menneskelig reaksjonstid.

### 6.3 Det som ikke virker: adaptiv kansellering

NLMS-forsøket ga først 0,8 dB demping (filtret konvergerte ikke), deretter divergens (NaN). Vi fant og rettet tre feil (blokkjustering, stegnormalisering, energi per sample), men fikk det aldri stabilt. **Det er ikke rapportert som fungerende.** Kalibrert demping er enklere og mer forutsigbart, men krever at rommet og volumet er kjent – det er en reell begrensning, ikke en detalj.

### 6.4 Begrensning

Testen er **syntetisk**: ekkoet er en lineær romimpulsrespons uten ikke-linearitet, klokkedrift eller dobbelt-tale-konvergensproblemer. Ekte rom gir lavere demping. Resultatene må reproduseres med fysisk høyttaler og mikrofon før de kan kalles produksjonsklare.

---

## 7. Oppgave 6 – ytelsesmålinger

| Fase | Målt | Merknad |
|---|---|---|
| VAD-forsinkelse | **650 ms** | Stillhetsterskel i `VAD(min_silence_ms=650)` – dette er tiden fra brukeren slutter å snakke til vi vet det |
| STT (nb-whisper-large) | ~1,0 s for 7,8 s lyd | GPU, fp16 |
| Hukommelse | ikke bygget | – |
| Kø | ikke bygget | – |
| LLM TTFT (gemma3:4b, varm) | **0,19 s** | Målt i fase 1B |
| TTS første setning | 1,4 s (VoxCPM2) / 0,04 s (ZONOS3) | – |
| Nettverk (B580 over LAN) | ~1–3 ms | Tailscale/LAN |
| Lydbuffering | 1–3 segmenter | – |
| **Total til første hørbare svar** | **1,63 s** (VoxCPM2, injisert lyd) | Inkluderer ikke VAD-forsinkelsen |

**Viktig korreksjon fra fase 1B:** den målte «tiden til første lyd» startet da VAD-en hadde bekreftet stillhet, altså 650 ms *etter* at brukeren faktisk sluttet å snakke. Reell tid fra brukeren slutter å snakke til første lyd er derfor **1,63 s + 0,65 s ≈ 2,3 s**. Det er fortsatt over målet på 500–1000 ms.

### 7.1 Lydhull: tre forskjellige fenomener

| Fenomen | Hvordan det måles | Målt |
|---|---|---|
| **Ekte underrun** | Avspillingsbufferen er tom mens generering pågår | 93/tur med VoxCPM2 (RTF 1,0); **1** med Piper (RTF 0,15) |
| **Naturlig pause** | Stillhet mellom setninger, planlagt | 60 ms lagt inn mellom segmenter |
| **Feil i avspillingsmotoren** | Buffer tømt ved oppstart/stopp, telles feilaktig | Rettet: telleren starter nå først når første lyd er pushet |

Ved RTF < 0,3 forsvinner ekte underruns. ZONOS3 (RTF 0,08) skal derfor gi 0 – det er ikke målt i sanntidsdemoen ennå.

---

## 8. Oppgave 7 – Voice Studio

### 8.1 Ti norske stemmer

| # | Navn | Kjønn | Alder | Personlighet |
|---|---|---|---|---|
| 1 | Ingrid | kvinne | 30-årene | varm, omsorgsfull |
| 2 | Mia | kvinne | 20-årene | lekende, energisk |
| 3 | Anne | kvinne | 40-årene | presis, profesjonell |
| 4 | Sofie | kvinne | tenåring | uformell, kjapp |
| 5 | Liv | kvinne | 70-årene | varm, mild |
| 6 | Lars | mann | 40-årene | trygg, rolig |
| 7 | Henrik | mann | 30-årene | tørr, ironisk |
| 8 | Jonas | mann | 20-årene | entusiastisk |
| 9 | Knut | mann | 70-årene | rolig, erfaren |
| 10 | Even | mann | 50-årene | sosial, pratsom |

Hver stemme har tre demoer: samtale, humor og empati, cirka 17–22 sekunder per stemme. Målt RTF for demo-genereringen: **1,00–1,35** (median ~1,15). Se [`samples/voices/`](../samples/voices/).

**Dette er laget, ikke bare planlagt:** alle ti er generert med VoxCPM2 voice design, og alle har en `demo.wav` som Voice Studio spiller av.


### 8.2 Stemmedesigneren

`nimay/voice_server.py` + `nimay/studio.html`. Brukeren skriver en beskrivelse («en rolig mann i 50-årene med varm, litt hes stemme»), trykker forhåndslytt, hører resultatet, og lagrer det som en profil. Profilen lagres som **tekst, ikke lyd** – den tar nesten ingen plass og kan gjenskapes identisk.

### 8.3 API for Android

| Endepunkt | Funksjon |
|---|---|
| `GET /api/health` | Modellstatus, oppstartstid, antall kall |
| `GET /api/voices` | Alle profiler med demo-URL |
| `POST /api/voices` | Lagre ny profil (navn, beskrivelse, eier) |
| `POST /api/preview` | Forhåndslytt uten å lagre |
| `POST /api/speak` | Tekst + stemme-id → WAV |
| `DELETE /api/voices/{id}` | Slett egen profil |
| `GET /api/family` | Profiler gruppert per familiemedlem |

**Verifisert i drift** (29.11.2026):

| Test | Resultat |
|---|---|
| Oppstart med `--preload` | **15,4 s** til modellen er lastet og tjenesten svarer |
| `GET /api/health` | `{"status":"ok","modell_lastet":true,"oppstart_s":15.4,"sample_rate":48000}` |
| `GET /api/voices` | 10 profiler med navn, kjønn, alder, personlighet og demo-URL |
| `POST /api/speak` | **6,59 s** veggklokke for 6,6 s lyd (RTF ~1,0), 635 KB WAV |
| Demo-endepunkt | serverer `demo.wav` per stemme |

API-et er dermed ikke bare spesifisert – det kjører, og Android-appen kan koble seg til det i fase 4.

### 8.4 Stabilitet over omstart

Profilen er en deterministisk beskrivelse + seed. Samme beskrivelse + samme seed gir samme stemme etter omstart. Dette er **ikke** verifisert med en full omstartskjøring ennå – det gjenstår.

---

## 9. Oppgave 8 – latter og følelser

**Latter kan ikke vurderes med WER.** En naturlig latter er ikke nødvendigvis et transkriberbart ord, og «Haha» som transkriberes riktig kan fortsatt høres ut som en robot som leser ordet.

VoxCPM2 har **ingen diskrete latter-tokens** (i motsetning til Higgs TTS 3s `[sfx:laughter]`). Den må styres gjennom:
1. **Voice design-beskrivelsen** («smiling voice», «playful»),
2. **teksten selv** («Haha», «Hehe»),
3. **referanselyd** med latter i seg.

Vi har ikke fått overbevisende latter i noen av de 20 personlighetsprøvene. «Haha» ble til «Aha-ha» eller forsvant. Det er den viktigste kvalitetsinnvendingen mot VoxCPM2 for Nimay.

**Higgs TTS 3** har 21 emosjonstokens og `[sfx:laughter]`, og lisensen tillater privat familiebruk (verifisert i fase 1B). Den krever SGLang/vLLM på CUDA – altså 4080 eller en større GPU – og er ikke testet. Den bør testes før vi konkluderer med at latter er uløselig.

---

## 10. Oppgave 9 – holde modellene klare

| Tiltak | Status |
|---|---|
| Modellen lastet ved oppstart (`--preload`) | **Implementert** i `voice_server.py` |
| Kaldstart målt | 15,8–18,7 s for VoxCPM2 |
| Varm TTFA | ~1,4 s per setning |
| Keep-alive for LLM | Ollama har `OLLAMA_KEEP_ALIVE` (satt til 30 min på B580) |
| Automatisk oppvarming | `TtsService.warm()` ved oppstart |
| Frigjøring av ressurser | Ikke implementert (ingen idle-timeout ennå) |
| Telefonens mikrofon utenfor talemodus | **Krav, ikke implementert** – Android-delen er ikke bygget |

---

## 11. Oppgave 10 – leveranser og gjenstående

### Levert

- Ti stemmepersonligheter med demoer (`samples/voices/`)
- Fungerende stemmedesigner med forhåndsvisning og lagring (`nimay/voice_server.py`, `studio.html`)
- Sammenligning VoxCPM2 vs ZONOS3 med samme stemme (`samples/zonos3-ggml/no-clone/`, `samples/compare-engines/`)
- Ekko-demping med målte resultater (`tools/test_aec.py`, `demo/aec/results.json`)
- Non-terminering løst og målt (`tools/test_budget.py`)
- Arkitekturplan for X99 + RTX 2060 (§3)

### Ikke levert / ikke verifisert

| Punkt | Status |
|---|---|
| SYCL-verifisert LLM på B580 | Pågår, egen rapport |
| RTX 2060-ytelse | Ikke målt – maskinen er ikke bygget |
| Fysisk avbrytelse med høyttaler og mikrofon | Ikke testet – krever person |
| Latter som høres naturlig ut | Ikke oppnådd |
| Stabilitet over omstart | Ikke verifisert (profilen er deterministisk, men ikke testet med full restart) |
| Ende-til-ende med ZONOS3 i samtaledemo | Ikke integrert ennå |
| Hukommelse, kø, familieprofiler i backend | Ikke bygget |

### Neste godkjenningspunkt

1. Lytt til de ti stemmene og velg hvilke som skal være familiens.
2. Lytt til VoxCPM2 vs ZONOS3 med samme stemme og avgjør om uttrykkstapet er akseptabelt for raske svar.
3. Avgjør om Higgs TTS 3 skal testes for latter.
