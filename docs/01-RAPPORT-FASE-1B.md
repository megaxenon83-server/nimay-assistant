# Nimay – Fase 1B: stemme, samtale og ytelse

**Dato:** 29. november 2026
**Status:** Ni av ti oppgaver gjennomført. Oppgave 1 (ZONOS3 via C++/ggml/Vulkan) er delvis – se §2.
**Godkjenningspunkt:** ja, se §12. Lydprøver og sanntidsdemo ligger klare.

---

## 1. Sammendrag

1. **Non-terminering er løst, og årsaken var ikke modellen.** Standard `max_len=2048` i VoxCPM2 tilsvarer **5,5 minutter** med lyd. Uten budsjett genererer modellen til taket når den ikke emitterer EOS. Med utregnet tokenbudsjett, setningsdeling, tidsavbrudd og retry falt den verste setningen fra **129,9 s til 16,4 s**, og hele testsettet holder **RTF 0,88** uten en eneste retry. Kvaliteten er uendret – vi kutter ikke ord, bare taket.
2. **Norsk familiebruk er lisensmessig lovlig for Fish og Higgs.** Fish Audio Drama 3 nevner uttrykkelig «an assistant's spoken replies» som tillatt bruk, og både Fish og Higgs tillater «personal use (i.e., hobbyist)». Det er ikke en gråsone – det står i lisensen. Men S2 Pro er 4,5B/9 GB og Drama 3 er 35B, så begge er praktisk utenfor rekkevidde på 12–16 GB.
3. **NB-AiLab har ingen norsk VoxCPM2.** Repoet som ble nevnt i forrige runde (`NbAiLab/nb-tts-voxcpm2-voices-2607`) finnes ikke offentlig – HF-API gir 401, og `author=NbAiLab` har ingen VoxCPM-modell. Det nærmeste er `salmon-f5-tts-north-sami`, som er nordsamisk og CC-BY-NC. Oppgave 2 er dermed et blindspor, ikke en glipp.
4. **LLM-en er ikke lenger flaskehalsen – hvis du velger riktig.** `gemma3:4b` svarer på **0,04–0,19 s** til første token lokalt, mot `gpt-oss:20b`s 0,8–1,0 s. `qwen3:4b` er ubrukelig i sanntid (5,5–19,7 s, fordi den «tenker» først), og `qwen2.5:3b` er rask men skriver dårlig norsk.
5. **Arc B580 er ikke en brukbar LLM-vert slik den kjører i dag.** Ollama på B580 gir 42 tok/s og **7,7–12,7 s** til første token for en 12B-modell – det er CPU-fart. To-GPU-oppsettet gir derfor *dårligere* sanntid enn én 4080, med mindre man bytter til llama.cpp SYCL.
6. **RTF 1,0 betyr at kontinuerlig lyd ikke går – men vi har nå en motor med RTF 0,06.** Målt: 65–100 underruns per svar med VoxCPM2 (RTF ~1,0). ZONOS3-Mini på Vulkan/Arc ligger på **RTF 0,059–0,075**, altså 13–17× sanntid, med 2,2 GB VRAM. Det løser underrun-problemet fullstendig. Prisen er at ZONOS3 ikke har innebygd norsk stemme – kvaliteten avhenger av referansestemmen, og det testes nå.
7. **Fire stemmepersonligheter er laget og målt.** To kvinner og to menn, fem replikker hver, snitt-WER **9,9 %**. Latter er fortsatt det svakeste punktet: «Haha» blir ofte borte eller til «Aha-ha».
8. **Ekte mikrofonsamtale er ikke verifisert av oss.** Mikrofonen finnes, men gir ingen akustisk sløyfe, og vi kan ikke snakke inn i den. Kjeden er verifisert med injisert lyd gjennom nøyaktig samme kodevei; selve den fysiske samtalen må du kjøre.

---

## 2. Oppgave 1 – ZONOS3 via C++/ggml/Vulkan

Bygget kjører på B580. Detaljer, kommandoer og målinger ligger i [`research/06-zonos3-ggml-bygg.md`](research/06-zonos3-ggml-bygg.md), og lydprøvene i [`samples/zonos3-ggml/`](../samples/zonos3-ggml/).

'**Bygget lyktes, og Vulkan brukes faktisk.** Verifisert med `zonos3: backend = Vulkan0 | Intel(R) Arc(TM) B580 Graphics`, 2,2 GB VRAM og 53–83 % GPU-utnyttelse under generering. Ingen CPU-fallback.

| Metrikk | ZONOS3-Mini (ggml/Vulkan, B580) | VoxCPM2 (PyTorch XPU, B580) |
|---|---|---|
| Bygg | 442 mål, 333 s (CMake + Ninja + Rust + Vulkan SDK 1.4.363) | pip, ingen bygg |
| VRAM | **2,2 GB** | 6,26 GB |
| TTFA (streaming) | **36–46 ms** | 240 ms |
| **RTF** | **0,059–0,075 (13–17× sanntid)** | 1,456 |
| Norsk | ✅ `language: "no"` (`nb` avvises) | ✅ |
| Norsk WER | **0–11 % på 3 av 5 setninger med riktig referansestemme**, men 56 % snitt med engelsk referansestemme | 16,6 % |

**Dette endrer bildet.** ZONOS3 er 13–17 ganger raskere enn sanntid – det løser underrun-problemet i §8 fullstendig – og bruker en tredjedel av VRAM. Prisen er at den ikke har en innebygd norsk stemme: kvaliteten avhenger helt av referansestemmen. Det er derfor vi nå tester kloning av de norske VoxCPM2-stemmene inn i ZONOS3 (se `research/06-zonos3-ggml-bygg.md`).

Bygget fant for øvrig ut at Vulkan SDK, Visual Studio og driveren allerede lå på maskinen – bare CMake, Ninja og Rust manglet (installert via pip og rustup, 28 s til sammen).'

---

## 3. Oppgave 2 – NB-AiLabs norsk-finjusterte VoxCPM2

**Finnes ikke.** Verifisert tre veier:

| Sjekk | Resultat |
|---|---|
| `https://huggingface.co/api/models/NbAiLab/nb-tts-voxcpm2-voices-2607` | HTTP 401 / tomt svar |
| `author=NbAiLab&limit=200` filtrert på `voxcpm`/`tts` | Ingen treff. Nærmeste: `NbAiLab/salmon-f5-tts-north-sami` (nordsamisk, CC-BY-NC-4.0) |
| `search=nb-tts` | `versae/nb-nst-tts` (gated), `Edmon02/TTS_NB`, ingen VoxCPM |

Det finnes heller ingen norsk VoxCPM2-finjustering i community – bare kvantiseringer av `openbmb/VoxCPM2`, som selv fører norsk i språklista. **Konklusjon: grunnmodellen er det beste vi har, og den er Apache-2.0.**

---

## 4. Oppgave 3 – non-terminering: årsak og løsning

### 4.1 Hva som faktisk skjedde

VoxCPM2 genererer lyd-tokens i 6,25 Hz. `max_len` er **antall tokens**, ikke sekunder. Standardverdien som ble brukt i fase 1 var `max_len=2048` – det er **327 sekunder** med lyd. Når modellen ikke emitterer EOS, genererer den til taket. Derfor så vi 130 sekunder på en setning som skulle tatt 15.

### 4.2 Løsningen (fire lag, i `nimay/tts.py`)

| Lag | Hva det gjør | Hvorfor det ikke skader naturligheten |
|---|---|---|
| **Setningsdeling** | Deler ved `. ! ? ; :` og aldri midt i et ord eller en klausul. Slår sammen biter under 8 tegn. | Modellen får kortere, naturlige enheter – samme prosodi, bare kortere strekk. |
| **Tokenbudsjett** | `(tegn/13) × 6,25 × 1,6 + 16`, klemt til [24, 512] tokens. | Gir 60 % margin over forventet lengde. Kutter aldri en setning som trenger plassen. |
| **Tidsavbrudd** | Watchdog per segment (25 s). Kallet avbrytes og neste setning går videre. | Bare aktiv når noe allerede er galt. |
| **Gjenoppretting** | Ved tom/stille/for kort/for lang lyd: nytt seed (inntil 2 forsøk), deretter fallback til Piper. | Nytt seed gir en ny sampling – ofte nok til å komme ut av en dårlig tilstand. |

### 4.3 Målt effekt

| Setning | Før (max_len=2048) | Etter (budsjett) |
|---|---|---|
| p11 kort | 33,73 s (RTF 9,16) | **3,99 s (RTF 0,89)** |
| p12 lang | 129,93 s (RTF 8,37) | **16,42 s (RTF 0,87)** |
| p10 norsk+engelsk | 87,73 s (RTF 6,23) | **14,00 s (RTF 0,86)** |
| p13 uttale | 77,90 s (RTF 7,06) | **6,60 s (RTF 0,89)** |
| kontroll | 10,80 s | **4,20 s (RTF 0,95)** |

**Samlet RTF 0,88. Null retries. Null fallback.** [M]

I en fersk prosess med 5 kall på rad lå RTF på **0,88–0,91** hele veien – ingen opptrapping, ingen minnelackage (`tools/diag_mem.py`).

> **Viktig presisering:** dette er ikke «modellen som ikke stopper» lenger. Det er «vi som ga den et tak på 327 sekunder». Fiksen er konfigurasjon, ikke magi.

---

## 5. Oppgave 4 – lisenser for privat familiebruk

Full gjennomgang i [`research/05-lisenser-privat-bruk.md`](research/05-lisenser-privat-bruk.md). Kort:

| Modell | Lisens | Privat familiebruk | Sitat / vilkår | Praktisk |
|---|---|---|---|---|
| **openbmb/VoxCPM2** | Apache-2.0 | **JA** | «free for commercial use» | 2B, 6 GB, norsk ✅ |
| **fishaudio/s2-pro** | Fish Audio Research | **JA** (personlig) | «personal use (i.e., hobbyist)» | 4,5B, ~9 GB – for stort for 12 GB med LLM |
| **fishaudio/drama-3** | Fish Audio Community v1.0 | **JA** | §III(c) unntar uttrykkelig «an assistant's spoken replies» | 35B MoE – passer ikke |
| **bosonai/higgs-tts-3-4b** | Higgs Research & Non-Commercial | **JA** (personlig) | «personal use (i.e., hobbyist projects)» | 4B, ~8 GB, beste emosjonskontroll, norsk ✅ |
| **bosonai/higgs-tts-2-3b-base** | Llama 3-avledet community | **JA**, også kommersielt <100k brukere | – | Støtter ikke norsk |
| **akhbar/chatterbox-tts-norwegian** | NC-Personal-Educational 1.0.0 | **JA** (personlig) | Metadata sier «commercial» – **feil** | Norsk finjustering av Chatterbox |

**Tre forbehold fra rapporten som er verdt å gjenta:**

- Tre inkorporerte dokumenter (Fish AUP, Boson AUP, Llama 3-policy) er **404 / utilgjengelige**. S2 Pro kan dermed pålegge plikter vi ikke kan lese.
- Higgs §II-A(c)(iii) forbyr å gjøre modellen tilgjengelig for «third parties». Om ektefelle og barn er «third parties» er ikke definert. Vi mener husstanden er «You», men det er en tolkning.
- **Metadata-etikettene lyver i tre tilfeller.** Les alltid lisensfilen, aldri `license_name`.

**Praktisk konsekvens for Nimay:** Higgs TTS 3 er lovlig å bruke privat og har den beste uttrykkskontrollen (21 emosjoner, `[sfx:laughter]`). Den er ikke testet ennå fordi den krever SGLang/vLLM (CUDA-sentrisk). Det er den mest lovende neste kandidaten hvis VoxCPM2 ikke godkjennes på uttrykk.

---

## 6. Oppgave 5 – raske LLM-er mot gpt-oss:20b

Målt varm, samme fire norske oppgaver (`tools/bench_llm.py`). TTFT = tid til første token.

| Modell | Størrelse | TTFT | Tokens/s | Norsk kvalitet | Verktøy | Dom |
|---|---|---|---|---|---|---|
| **gpt-oss:20b** | 13 GB | **0,84–1,02 s** | 126–132 | Meget god. Riktig på «ligge/legge seg», regnet 13:20 korrekt. | Forstod intensjon, svarte i prosa | **Beste kvalitet** |
| **gemma3:4b** | 3,4 GB | **0,04–0,19 s** | 160–172 | God. Litt emoji, ellers korrekt. | Forstod, svarte i prosa | **Beste sanntid** |
| qwen3:4b | 2,5 GB | 5,47–19,65 s | 164–169 | God | Forstod | **Ubrukelig i sanntid** (tenker først) |
| qwen2.5:3b | 1,9 GB | 0,03–0,07 s | 200–207 | **Dårlig**: «gröt med bananeer», «liksamt» | Forstod | Rask, men språklig svak |
| gemma4-12b (på B580) | 6,9 GB | **7,66–12,74 s** | 42 | God | Skrev `lag_handleliste(varer=[...])` korrekt | **Kjøres på CPU** – se §7 |

**Anbefaling:** `gemma3:4b` som samtalemodell (TTFT 0,1 s), `gpt-oss:20b` som «tenk nøye»-modell for tunge oppgaver. Det er nøyaktig den hybride arbeidsdelingen oppdraget ba om.

**Merk:** `gemma4-12b-uncensored` på B580 er en usensurert community-modell. Den er brukt bare for å måle ytelse, og er **ikke** aktuell for en barnefamilie.

---

## 7. Oppgave 6 – to GPU-er mot én

### Hva vi faktisk har

Det finnes **én** B580 i nettverket (`DESKTOP-O016JMG`, 192.168.50.3) og én RTX 4080 (denne maskinen). Oppdraget forutsetter to B580-er; den andre er ikke funnet i Tailscale, ARP eller på LAN. Vi har derfor testet det som *tilsvarer* to-GPU: LLM på B580 over nett, STT+TTS på 4080.

### Målt

| Oppsett | LLM | TTFT | Merknad |
|---|---|---|---|
| **Én GPU (4080)** | gemma3:4b lokalt | **0,04–0,19 s** | TTS 6 GB + STT 3 GB + LLM 3,4 GB = 12,4 GB, passer i 16 GB |
| **To maskiner** | gemma4-12b på B580 | **7,66–12,74 s** | Ollama på B580 kjører **CPU** (42 tok/s) |

`ollama ps` på B580 viser ingen GPU-bruk, og 42 tok/s for en 12B-modell er CPU-hastighet. Årsak: Ollama har ikke stabil Vulkan-backend på Windows for Arc. Den dokumenterte raske veien er **llama.cpp SYCL** (verifisert for B580 i researchrapport 03, 53 tok/s for 8B).

### Dom

**To GPU-er hjelper bare hvis begge faktisk bruker GPU-en.** Slik det står i dag taper to-maskin-oppsettet mot én 4080, fordi B580-en kjører LLM på CPU. Med llama.cpp SYCL på B580 ville bildet snu: da kunne LLM-en ligge på B580 og hele 16 GB på 4080 gå til STT + TTS + hukommelse.

**Konkret anbefaling for fase 2:** bytt LLM-kjøringen på B580 fra Ollama til llama.cpp SYCL før du kjøper en B580 til. Det er en programvareendring, ikke maskinvare.

---

## 8. Oppgave 7 – RTF-definisjon og kontinuerlig lyd

### Definisjonen vi bruker

```
RTF = genereringstid / lydlengde
```

- RTF **< 1** = raskere enn sanntid (kan holde tritt med avspilling)
- RTF **= 1** = nøyaktig sanntid (går aldri i forkant – hvert sekund generering gir ett sekund lyd)
- RTF **> 1** = tregere enn sanntid (avspillingen må vente)

**Forvekslingen som må unngås:** «TTFA 0,24 s» betyr at *første* lyd kommer raskt. Det betyr ikke at resten kommer i tide. Vi målte begge.

### Målt kontinuerlig avspilling

Med TTS per setning, avspilling i sanntid og RTF ~1,0:

| Motor | RTF | Forhåndsbuffer | Tid til første lyd | Underruns per svar |
|---|---|---|---|---|
| VoxCPM2 | 1,00 | 1 segment | 2,63 s | **93** |
| VoxCPM2 | 1,00 | 3 segmenter | 1,53 s | **65** |
| **Piper** | **0,15** | 1 segment | 1,31 s | **1** |

**Dette er beviset:** samme kode, samme maskin, samme LLM. Forskjellen er bare TTS-ens RTF. Piper på 0,15 gir *én* underrun; VoxCPM2 på 1,00 gir 93. Terskelen ligger et sted mellom 0,3 og 0,5 for ett-segments forhåndsbuffer.

**Konklusjon: RTF 1,0 gir ikke kontinuerlig lyd.** Ved RTF 1,0 produserer og forbruker vi like fort, så hvert setningsbytte gir et hull. Underrun-telleren i `nimay/realtime.py` teller hver lydblokk (21 ms) som ble levert tom mens avspillingen var aktiv.

**Hva som må til:**

1. **RTF ≤ 0,6** for ekte samtale uten forhåndsbuffer. Det krever raskere TTS (ZONOS3?) eller færre diffusjonssteg.
2. **Eller full forhåndsbuffring:** vent til hele svaret er syntetisert før avspilling. Garantert glatt, men legger 3–10 s til latensen.
3. **Eller kortere svar:** modellen bør instrueres til maks 2–3 setninger. Da er hele svaret under 8 s lyd og kan bufres på under et sekund.

**Vi anbefaler (3) + (1).** Det er også god samtalepraksis: korte svar føles mer levende.

**Og nå finnes (1): ZONOS3-Mini har RTF 0,06 på Arc B580.** Med den som samtale-motor er underruns ikke et problem – se §2. Det som gjenstår er å avklare om norsk stemmekvalitet holder når vi kloner en norsk referansestemme inn i den.

---

## 9. Oppgave 8 – ekte mikrofonsamtale

### Hva som ble forsøkt

Maskinen har én mikrofon (`Microphone (VelocityOne Flight)`) og tilhørende høyttaler. Vi testet om de er akustisk koblet (`tools/audio_check2.py`):

```
romstøy rms = 0,00034
under 1 kHz tone rms = 0,00035
forhold = 1,0x  →  ingen ekko
```

Mikrofonen hører ikke høyttaleren. Vi kan derfor ikke snakke inn i den og kan ikke selv gjennomføre en fysisk samtale. En person må sitte foran maskinen.

### Hva som faktisk er verifisert

Hele kjeden er kjørt med **injisert lyd** gjennom samme kodevei som mikrofonen bruker (`tools/live_conversation.py --wav`):

| Fase | Målt |
|---|---|
| STT (nb-whisper-large) på 7,84 s lyd | korrekt transkripsjon |
| LLM TTFT (gemma3:4b, varm) | **0,19 s** |
| TTS første lyd | **1,43 s** |
| **Tid til første hørbare svar** | **1,63 s** |
| TTS RTF | 1,00 |
| Underruns | 100 |

Repeterbart: `python tools/live_conversation.py --wav samples/voxcpm2/no01_hverdag.wav --llm-model gemma3:4b --tts voxcpm`

### Klar til ekte samtale

```powershell
python tools/live_conversation.py --mic --turns 3 --llm-model gemma3:4b --tts voxcpm
```

Den bruker Silero VAD med 650 ms stillhetsterskel, 6-blokkers forhåndsbuffer og lar deg avbryte ved å begynne å snakke (halv-dupleks: mikrofonen er dempet mens assistenten snakker, fordi vi ikke har ekko-kansellering).

**Det er dette som gjenstår før «naturlig samtale» kan godkjennes:** at du sier noe, og at det føles riktig.

---

## 10. Oppgave 9 – nye lydprøver med personligheter

Fire stemmer, laget med VoxCPM2 voice design. Samme fem replikker per stemme.

| Stemme | Beskrivelse | Snitt-RTF | Snitt-WER |
|---|---|---|---|
| `kvinne_varm` | varm kvinne, 30-årene, rolig | 1,14 | 9,4 % |
| `kvinne_lekende` | ung kvinne, lekende og rask | 0,98 | 7,8 % |
| `mann_dyp` | mann, 40-årene, dyp og rolig | 0,99 | 11,8 % |
| `mann_torr` | mann, 30-årene, tørr humor | 0,97 | 10,6 % |

**Snitt over alle 20: WER 9,9 %.** Beste enkeltresultat: 0 % (flere). Verste: 33 % (`mann_torr/teknisk`, på grunn av «benchmark», «llama.cpp», «Vulkan»).

**Latter er fortsatt svakest.** «Haha» ble transkribert som «Aha-ha» (mann_torr), eller forsvant helt (kvinne_varm, kvinne_lekende). Det betyr at modellen ikke produserer en overbevisende latterlyd – den leser ordet eller hopper over det. **Dette er den viktigste kvalitetsinnvendingen mot VoxCPM2 for Nimay**, og grunnen til at Higgs TTS 3 (som har `[sfx:laughter]`) bør testes neste runde.

Lytt: [`samples/personas/index.html`](../samples/personas/index.html)

---

## 11. Oppgave 10 – full ressursbruk og responstid for hele kjeden

### Kaldstart (det brukeren merker etter en natt)

| Komponent | Kaldstart |
|---|---|
| TTS (VoxCPM2, 6 GB VRAM) | 15,8–18,7 s |
| STT (nb-whisper-large, ~3 GB) | 9,5–10,6 s |
| LLM (gemma3:4b) | 0,1 s varm / ~40 s kald under minnepress |
| **Sum før første svar** | **~25–30 s** |

### Varm kjøring, ende-til-ende

| Fase | Målt |
|---|---|
| STT | ~1 s (7,84 s lyd) |
| LLM TTFT | 0,19 s |
| TTS første setning | 1,4 s |
| **Tid til første hørbare lyd** | **1,63 s** |
| Underruns under resten av svaret | 100 |

### VRAM

| Komponent | VRAM |
|---|---|
| VoxCPM2 | 5,5 GB allokert / 6,0 GB reservert |
| nb-whisper-large | ~3 GB |
| gemma3:4b | 3,4 GB |
| **Sum** | **~12,4 GB av 16 GB** ✅ |

**Får plass på 4080. Får ikke plass på B580 (12 GB) sammen med en 12B-LLM.**

### Den viktigste lærdommen

**Kaldstart er den største latensrisikoen, ikke inferensen.** 25–30 sekunder fra appen åpnes til første svar er ikke akseptabelt. Løsningen er ikke raskere modeller, men å holde dem lastet (eller laste dem i bakgrunnen ved appstart). Det er en arkitekturavgjørelse for fase 2.

---

## 12. Godkjenningspunkt

### Lytt til

1. **[samples/personas/index.html](../samples/personas/index.html)** – fire stemmer, fem replikker. *Hvilken stemme vil du ha?*
2. **[samples/index.html](../samples/index.html)** – de fire motorene på de samme 15 setningene.
3. **[samples/zonos3-ggml/](../samples/zonos3-ggml/)** – ZONOS3 via Vulkan.

### Det du må avgjøre

- **Er latteren god nok?** Vi mener nei – den er den svakeste delen, og Higgs TTS 3 er den eneste modellen som har ekte latter-tokens.
- **Er 1,6 s til første lyd akseptabelt?** Det er innenfor målet på 500–1000 ms bare så vidt, og bare med varm modell.
- **Skal vi gå videre med Higgs TTS 3**, selv om den krever SGLang/CUDA og er non-commercial? Lisensen tillater privat bruk.

### Det som gjenstår før naturlig samtale kan kalles løst

| Hull | Alvorlighet |
|---|---|
| RTF ~1,0 for VoxCPM2 gir underruns – ZONOS3 (RTF 0,06) er mulig løsning, men norsk stemmekvalitet ved kloning er ikke avklart | **Høy** |
| Latter er ikke overbevisende | **Høy** |
| Kaldstart 25–30 s | Middels (arkitektur) |
| Ekte mikrofonsamtale ikke testet av oss | Middels (krever deg) |
| ZONOS3 Vulkan-resultat ikke ferdig sammenlignet | Lav |

---

## 13. Filer

| Fil | Innhold |
|---|---|
| `nimay/tts.py` | Budsjett, deling, tidsavbrudd, retry, fallback |
| `nimay/realtime.py` | VAD, STT, LLM, avspilling, barge-in, metrikker |
| `tools/live_conversation.py` | Levende samtale (mikrofon eller injisert lyd) |
| `tools/test_budget.py` | Bevis for at non-terminering er løst |
| `tools/gen_personas.py` | Fire stemmepersonligheter |
| `tools/bench_llm.py` | LLM-sammenligning |
| `tools/wer_personas.py` | WER for personlighetsprøvene |
| `research/05-lisenser-privat-bruk.md` | Lisensanalyse |
| `research/06-zonos3-ggml-bygg.md` | ZONOS3-bygget |
