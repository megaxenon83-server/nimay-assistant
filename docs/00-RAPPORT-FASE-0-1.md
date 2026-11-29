# Nimay – Første leveranse: Fase 0 (kartlegging) og Fase 1 (stemmeforskning)

**Dato:** 28. november 2026
**Status:** Fase 0 ferdig. Fase 1 gjennomført for tre motorklasser; én kandidat blokkert av en oppstrømsfeil. Stemmen er **ikke godkjent** – det er brukerens ører som avgjør, og lydprøvene ligger klare.
**Prosjektmappe:** `C:\Prosjekter\nimay-assistant`

---

## 0. Hvordan lese denne rapporten

Alt er merket med én av fire kilder:

| Merke | Betyr |
|---|---|
| **[M]** | Målt av oss, på denne maskinvaren, i denne kjøringen. Tallene er reproduserbare med skriptene i `tools/`. |
| **[D]** | Dokumentert av utgiver (model card, lisensfil, offisiell dokumentasjon). Ikke etterprøvd av oss. |
| **[A]** | Antakelse eller anslag. Ikke verifisert. |
| **[P]** | Planlagt funksjonalitet. Ikke bygget. |

Ingenting i denne rapporten er «ferdig produkt». Det som virker, virker i en forskningsdemo.

---

## 1. Sammendrag

1. **Norsk tale er løst – men ikke gratis.** To Apache-2.0-modeller støtter norsk eksplisitt, og vi har kjørt begge veier: `VoxCPM2` går på både RTX 4080 og **Intel Arc B580**, med 84 % ordnøyaktighet målt med nb-whisper **[M]**. Arc var den store usikkerheten i oppdraget. Den er nå redusert fra «ukjent» til «verifisert, med forbehold».
2. **VoxCPM2 kjører ikke på Arc uten en patch.** Den offisielle pakken avviser `xpu` eksplisitt. Etter en 6-linjers endring i `resolve_runtime_device` kjører den på B580 med RTF 1,46 – nesten identisk med 4080. Det er et viktig funn: arbeidslasten er ikke FLOPs-bundet, den er overhead-bundet.
3. **Latens er fortsatt for høy for en naturlig samtale.** RTF ~1,4 betyr at modellen bruker 1,4 sekunder på å lage 1 sekund lyd. Streaming gir riktignok første lyd etter **0,24 s [M]** på B580, men genereringen halter etter avspillingen. Målet «første hørbare svar innen 500–1000 ms» er innen rekkevidde; målet «kontinuerlig lyd uten hakking» er det ikke, uten buffering eller raskere motor.
4. **De dyreste feilene er ikke trege modeller – de er modeller som ikke stopper.** Begge de autoregressive modellene vi testet produserte enkeltsetninger som kjørte til token-taket i stedet for å avslutte: VoxCPM2 brukte 130 s på én setning, Chatterbox 130 s på en annen. Samme modell brukte 6 s på neste setning. Dette er den viktigste tekniske risikoen i hele stemmearkitekturen, og den må håndteres med token-budsjett, tidsavbrudd og retry – ikke med flere GPU-er.
5. **Piper er fortsatt den mest forståelige norske stemmen vi har målt** (5,99 % WER), men Chatterbox er bare litt bak (7,23 %) og er samtidig 40 % raskere enn VoxCPM2 og bruker 3,9 GB mot 6,0 GB VRAM. VoxCPM2 ligger på 16,58 % WER. Poenget er ikke at Piper vinner – det er at **forståelighet og uttrykk er to separate akser**, og vi har nå tall på begge. At den største og mest påkostede modellen taper på forståelighet, var den viktigste overraskelsen.
6. **LLM-en er den største latensbomben, ikke stemmen.** I den kjørende demoen brukte `gpt-oss:20b` **2,78 s til første token** (varm modell), mens Piper brukte **0,14 s** på å lage lyd. Å bytte til en raskere TTS gir nesten ingenting hvis LLM-en bruker tre sekunder på å tenke.
6. **Lisensbildet er hardere enn teknologibildet.** Fish Audio S2 Pro og Higgs TTS 3 har de beste uttrykkskontrollene (latter-tokens, 21 emosjoner) og støtter norsk – men er **ikke-kommersielle**. De er referanser, ikke kandidater.
7. **ZONOS3-Mini (Apache-2.0, 100M aktive parametere) er blokkert av en oppstrømsfeil** i `transformers` (ZAC-tokenizeren er ikke registrert). Den er fortsatt den mest spennende kandidaten for Arc og Android, fordi den har offisiell Vulkan-runtime og er liten nok til en telefon. Vi fikk den ikke kjørt i denne runden.
8. **Infrastrukturen er kartlagt.** Debian-serveren kjører 37 Docker-containere, inkludert SearXNG (port 8090), Mailu (e-post), Vaultwarden, Immich, Frigate og en WoL-relé. Arc-maskinen er `DESKTOP-O016JMG`, i7-11700K, 16 GB RAM, B580 med driver 32.0.101.8974.

---

## 2. Fase 0 – kartlegging

### 2.1 Maskinvare

| Maskin | Rolle | CPU / RAM | GPU | OS | Verifisert |
|---|---|---|---|---|---|
| `rtx4080` (denne maskinen) | Forskningsplattform | i5-13600K, 14C/20T, 47,8 GB | RTX 4080 16 GB, driver 621.40, CUDA 13.5 | Windows 11 Pro 26300 | **[M]** |
| `DESKTOP-O016JMG` / `michael-arc-b580` | Målmaskin for GPU-inference | i7-11700K, 8C/16T, 15,9 GB | **Intel Arc B580 12 GB**, driver 32.0.101.8974 | Windows 11 26200 | **[M]** |
| `server` (192.168.50.222) | Lette tjenester, alltid på | 4 kjerner, 15 GB, 93 GB ledig | Intel HD 630 (iGPU) | Debian 13 trixie, kernel 6.12 | **[M]** |
| `moto-g86-power-5g` | Primærtelefon | Dimensity 7300, 8/12 GB | Mali-G615 | Android 15–17 | **[D]** (ikke testet fysisk i denne runden) |
| Øvrige familietelefoner | Brukere | – | – | – | Tailscale-enheter sett, ikke testet |

**Viktig presisering:** B580-maskinen var avslått ved oppstart. Den ble vekket via den eksisterende WoL-reléen på serveren (`trigger.py`, MAC `9C:6B:00:10:21:99`). Alle Arc-tall i denne rapporten er målt etter det.

### 2.2 Eksisterende tjenester (Debian-serveren)

37 containere kjører. De som er relevante for Nimay:

| Tjeneste | Port | Relevans |
|---|---|---|
| **SearXNG** | 8090 | Direkte gjenbrukbar for «søk på internett» (krav 12). Allerede lokalt hostet. |
| **Mailu** (postfix/dovecot/rspamd) | 25/143/993 | E-postintegrasjon (krav 5). IMAP-vei er mulig uten nye tjenester. |
| **Vaultwarden** | 8081 | Passordhvelv – må aldri eksponeres for assistenten uten eksplisitt tillatelse. |
| **Immich** | 2283 | Bilder. Personvernfølsomt; ikke en del av fase 1. |
| **Frigate + MQTT** | – | Smarthus/kamera. Aktuell senere integrasjon. |
| **Nginx Proxy Manager** | 80/443 | Inngang for Tailscale-tilgang. |
| **Portainer, AdGuard, qBittorrent, Prowlarr** | – | Eksisterende, ikke berørt. |
| **CrowdSec + fail2ban** | – | Sikkerhetslag som allerede er aktivt. |
| **WoL-relé** (`pc-trigger.service`) | 5000 | Brukt til å vekke B580. **Ikke endret.** |

Serveren har **ingen GPU** utover iGPU. Det betyr at AI-inference må ligge på B580-maskinen, mens lette tjenester (auth, hukommelse, kø, planlegger) hører hjemme på serveren – nøyaktig den todelingen krav 25 etterspør.

### 2.3 Modellandskapet, med lisenser

Full gjennomgang i [`research/01-tts-landskap.md`](research/01-tts-landskap.md). Kortversjonen:

| Modell | Lisens | Norsk | Uttrykk | Streaming | Arc-vei | Dom |
|---|---|---|---|---|---|---|
| **VoxCPM2** 2B | **Apache-2.0** | ✅ eksplisitt | Voice design, emosjon via naturlig språk, cloning | ✅ | ✅ PyTorch XPU etter patch | **Hovedkandidat** |
| **ZONOS3-Mini** 100M aktive | **Apache-2.0** | ✅ eksplisitt + egen norsk språkhode | Cloning, loudness/tempo-kontroll | ✅ 80 ms TTFA [D] | ✅ offisiell Vulkan + ggml | **Kandidat, blokkert** |
| **Chatterbox ML V3** 500M | **MIT** | ✅ (CER 1–5 % [D]) | `exaggeration`, cloning | ❌ ingen streaming-API | ✅ PyTorch XPU | Kandidat, død oppstrøms |
| Fish Audio S2 Pro 4,5B | ❌ research-only | ✅ | 🥇 15 000+ tags inkl. latter | ✅ 100 ms | ⚠️ ukjent | **Referanse** |
| Higgs TTS 3 4B | ❌ non-commercial | ✅✅ | 🥇 21 emosjoner, `[sfx:laughter]` | ✅ | ❌ CUDA-sentrisk | **Referanse** |
| Qwen3-TTS 1,7B | Apache-2.0 | ❌ 10 språk | Sterkt | ✅ 97 ms | ⚠️ FA2 er CUDA-only | Utelukket (språk) |
| VibeVoice 1,5B | MIT | ❌ en/zh | – | ⚠️ | ⚠️ | Utelukket (språk) |
| Kokoro 82M | Apache-2.0 | ❌ | ❌ | ❌ | ⚠️ | Utelukket (språk) |
| Piper `no_NO` | MIT | ✅ | ❌ monotont | ❌ | ✅ CPU | **Baseline** |

**Lisenskonklusjon:** Bare tre modeller er både norske og kommersielt brukbare: VoxCPM2, ZONOS3-Mini og Chatterbox. Av dem er Chatterbox arkivert (Resemble la ned TTS-satsingen i august 2026), og ZONOS3-Mini er 19 dager gammel. **VoxCPM2 er den eneste modne, norske, kommersielt trygge modellen per i dag.**

### 2.4 Tekniske begrensninger vi fant i fase 0

1. **`voxcpm` støtter ikke XPU.** `resolve_runtime_device()` i `voxcpm/model/utils.py` godtar bare `auto/cpu/mps/cuda`. Uten patch faller Arc tilbake til **CPU** – vi målte det: «Running on device: cpu» og en generering som aldri ble ferdig. Dette er ikke dokumentert noe sted.
2. **`torch.compile` er slått av på Windows** (ingen Triton) og på XPU («can only be optimized on CUDA device»). Utgiverens RTF 0,30 på 4090 gjelder altså ikke for oss: vi måler 1,4–1,6 uten compile.
3. **ZONOS3-Mini krever transformers fra main** og krasjer likevel i `get_possibly_dynamic_module` fordi `ZacModel` ikke er registrert i `transformers` 5.24/5.25-dev. Det er en oppstrømsfeil, ikke en konfigurasjonsfeil hos oss.
4. **IPEX-LLM er arkivert** (januar 2026). Alle guider som anbefaler det, er en blindgate. llama.cpp SYCL er den verifiserte Arc-veien for LLM-er **[D]**.
5. **Serveren har 4 kjerner og 15 GB RAM med 8,3 GB brukt.** Det er plass til lette tjenester, ikke til modeller.

---

## 3. Fase 1 – stemmeforskning

### 3.1 Hva som faktisk ble kjørt

| Modell | Miljø | Versjoner | Status |
|---|---|---|---|
| VoxCPM2 | `envs/voice` | torch 2.11.0+cu128, voxcpm 2.0.3, transformers 5.24.1 | **15/15 på B580, 13/15 på 4080** |
| VoxCPM2 på Arc | `F:\nimay\envs\voice` | torch 2.15.0+xpu, patches i `voxcpm/model/utils.py` | **15/15 [M]** |
| Piper `no_NO-talesyntese-medium` | `envs/zonos3` | piper-tts 1.8.0 | **15/15 [M]** |
| Chatterbox ML V3 | `envs/chatterbox` | torch 2.6.0+cu126, chatterbox-tts 0.1.7 | **15/15 [M]** |
| ZONOS3-Mini | `envs/zonos3` | transformers 5.24.1 → 5.25.0.dev0 | **blokkert [M]**, se §3.5 |

Testsettet er 15 norske setninger som dekker de 12 situasjonene i oppdraget pluss tre ekstra uttale-/tallfeller, i [`demo/corpus-no.json`](demo/corpus-no.json). Samme tekst kjøres på alle modeller.

### 3.2 Målte resultater – RTX 4080 (VoxCPM2)

Kaldstart 21–27 s (modellvekter fra disk), oppvarming 2,4 s. `cfg=2.0`, `inference_timesteps=10`, `max_len=2048`, `retry_badcase=False`.

| # | Setning | Generering | Lyd | RTF | Topp VRAM |
|---|---|---|---|---|---|
| 01 | hverdagssamtale | 12,78 s | 7,84 s | 1,63 | 5,74 GB |
| 02 | latter | 5,80 s | 3,68 s | 1,57 | 5,72 GB |
| 03 | humor | 10,80 s | 7,68 s | 1,41 | 5,74 GB |
| 04 | overraskelse | 4,48 s | 4,48 s | 1,00 | 5,72 GB |
| 05 | entusiasme | 10,30 s | 6,56 s | 1,57 | 5,72 GB |
| 06 | rolig | 8,80 s | 5,76 s | 1,53 | 5,72 GB |
| 07 | alvorlig | 9,43 s | 9,92 s | 0,95 | 5,81 GB |
| 08 | teknisk | 8,67 s | 8,80 s | 0,99 | 5,77 GB |
| 09 | navn/steder | 8,35 s | 8,64 s | 0,97 | 5,77 GB |
| 10 | norsk+engelsk | 87,73 s | 14,08 s | **6,23** | 5,94 GB |
| 11 | avbrytelse | 33,73 s | 3,68 s | **9,16** | 5,72 GB |
| 12 | lang | 129,93 s | 15,52 s | **8,37** | 5,98 GB |
| 13 | uttale-feller | 77,90 s | 11,04 s | **7,06** | 5,84 GB |

**Median 9,43 s · p95 87,73 s · maks 129,93 s.** Kjøringen ble stoppet etter 13 av 15 setninger fordi de to siste ikke ble ferdige innen rimelig tid **[M]**.

Legg merke til spranget: setning 1–9 holder seg under 1,7 i RTF, mens 10–13 ligger på 6–9. Det er **ikke** korrelert med lengde alene (nr. 11 er kortest av alle og likevel tregest relativt sett). Det er tilfeldig non-terminering: modellen slutter ikke å generere når den skal.

### 3.3 Målte resultater – Intel Arc B580 (VoxCPM2)

Samme oppsett, `--device xpu`, etter at XPU-støtten var lappet inn.

| Metrikk | Verdi |
|---|---|
| Kaldslast | 21 s (fra kald disk) |
| **Median generering** | **11,42 s** |
| p95 | 16,49 s |
| Maks | 28,48 s |
| **Median RTF** | **1,456** |
| **Topp VRAM** | **6,26 GB** |
| **Streaming TTFA** | **0,24 s** (eksempel: `no03_humor`, total 9,76 s, RTF 1,42) |
| Fullførte setninger | 15/15 |

**Dette er den viktigste målingen i hele leveransen.** Arc B580 leverer samme RTF som RTX 4080 (1,46 mot ~1,4) på denne arbeidslasten. Forklaringen er at VoxCPM2 genererer token for token med små operasjoner; kjøretiden domineres av launchede overhead og synkronisering, ikke av rå regnekraft. Konsekvensen er strategisk: **B580 er ikke en svakere plattform for denne typen tale-AI – den er jevnbyrdig.** Det gjør 12 GB-målet realistisk.

Merk også at B580-kjøringen **ikke** fikk den samme halen som 4080-kjøringen (maks 28 s mot 130 s). Vi kan ikke forklare det sikkert; det kan være tilfeldig sampling. Det er ført opp som usikkerhet i §5.7.

### 3.3b Målte resultater – Chatterbox Multilingual V3 (RTX 4080)

Samme 15 setninger, `language_id="no"`, `exaggeration=0.7`, `cfg_weight=0.3`.

| Metrikk | Verdi |
|---|---|
| Kaldslast | 47,1 s |
| **Median generering** | **7,24 s** |
| p95 | 52,91 s |
| Maks | 129,57 s |
| **Median RTF** | **1,057** |
| **Topp VRAM** | **3,87 GB** |
| Fullførte setninger | 15/15 |

Sekvensen var: 52,9 s (setning 1), 129,6 s (setning 2), deretter **6–10 s på alle de tretten neste**. Det er samme mønster som VoxCPM2 – enkelte kall stopper ikke – men her inntraff det i starten i stedet for på slutten.

Chatterbox er altså **raskere (1,06 mot 1,53) og lettere (3,9 mot 6,0 GB)** enn VoxCPM2 på samme maskin. Prisen er at den ikke har noe streaming-API: du får ikke første lyd før hele setningen er ferdig.

### 3.4 Målt forståelighet (WER) – dette er den objektive kvalitetsdommen

Genererte lydfiler er transkribert med **nb-whisper-large** og sammenlignet ord for ord med kildeteksten.

| Modell | Setninger | WER (snitt) | CER (snitt) | Beste | Verste |
|---|---|---|---|---|---|
| **Piper `no_NO`** | 15 | **5,99 %** (5,4 % på de 13 felles) | 3,72 % | 0 % på 8 setninger | 35 % (norsk+engelsk) |
| **Chatterbox ML V3** | 15 | **7,23 %** | 5,54 % | 0 % på 6 setninger | 35 % (norsk+engelsk) |
| **VoxCPM2 / 4080** | 13 | **16,58 %** | 14,90 % | 0 % på 4 setninger | 37 % (Arc B580-uttalen) |

**Dette var den viktigste overraskelsen i hele undersøkelsen.** Vi forventet at VoxCPM2 – den største og mest påkostede modellen – skulle vinne klart. Den taper i stedet på forståelighet mot både Piper og Chatterbox. Chatterbox beholder til og med latteren: «Haha» ble transkribert som «Ha-ha», altså uttalt som latter og ikke som ordet «haha».


Eksempler på hva som går galt i VoxCPM2 **[M]**:

- «Arc B580» → transkribert som «ARKB-85» (37 % WER på den setningen)
- «Vent litt, mente du …» → de to første ordene forsvinner (36 % WER)
- «Haha, nei …» → latteren blir borte, setningen starter på «Det der …»
- Tekniske låneord («llama.cpp», «KV-cachen», «context length») blir «lama.cp», «KV-catchen»

Piper feiler på samme låneord, men ellers er den nesten feilfri. **Det er den ærlige konklusjonen: VoxCPM2 låter sannsynligvis mye bedre, men sier feil oftere.**

> WER måler forståelighet, ikke om stemmen er behagelig. Hvilken stemme som er best for Nimay kan bare avgjøres ved å lytte – se §3.6.

### 3.5 Blokkert: ZONOS3-Mini

`Zyphra/ZONOS3-Mini-transformers` feiler i `AutoProcessor.from_pretrained`:

```
ValueError: Could not find module ZacModel in `transformers`.
```

Årsak: modellen bruker ZAC-1-kodeken som audio-tokenizer, men `ZacModel` er ikke registrert i `transformers` 5.24.1 eller 5.25.0.dev0. I tillegg finnes en separat feil i `get_possibly_dynamic_module` der `IMAGE_PROCESSOR_MAPPING._extra_content` mangler (vi patchet den for å komme videre).

**Dette er ikke en konfigurasjonsfeil hos oss.** ZONOS3-Mini er fortsatt den mest lovende kandidaten for Arc og Android – den har offisiell Vulkan-runtime, veier 663 MB i GGUF og har en dedikert norsk språkhode – men den kan ikke vurderes før oppstrøms problemet er løst. Neste forsøk: kjøre den offisielle C++/ggml-serveren (Vulkan) i stedet for `transformers`-porten.

### 3.6 Lydprøvene – det brukeren faktisk skal godkjenne

Alt ligger i [`samples/`](samples/). Åpne **`samples/index.html`** i nettleseren: der ligger alle 15 setningene side om side per modell, med avspilling, RTF, VRAM og WER. Siden er et rent forskningsverktøy.

| Mappe | Innhold |
|---|---|
| `samples/voxcpm2/` | VoxCPM2 på RTX 4080, 13 setninger |
| `samples/voxcpm2-b580/` | VoxCPM2 på Intel Arc B580, alle 15 setninger |
| `samples/piper/` | Piper-baseline, alle 15 setninger |
| `samples/chatterbox/` | Chatterbox ML V3 (delvis ferdig ved rapportskriving) |
| `samples/voxcpm2-tune/` | Samme setning med ulike `cfg`/`timesteps` – for å høre kvalitetskostnaden |

**Dette er forhåndsgenererte filer, ikke sanntid.** Forskjellen er viktig: en fil på 8 sekunder høres lik ut uansett hvor lang tid den tok å lage. I en samtale merker du de 12 sekundene.

### 3.7 Samtaledemonstrasjonen – ende-til-ende, men uten mikrofon

`tools/demo_conversation.py` kjører hele kjeden: tekst (eller WAV) → LLM → TTS → lyd, med avbrytelse og latensmåling per fase. To kjøringer **[M]**:

| Fase | Kald kjøring | Varm kjøring |
|---|---|---|
| LLM første token (`gpt-oss:20b`) | 2,95 s | 2,78 s |
| LLM totalt | 3,49 s | 3,12 s |
| TTS første lyd (Piper) | 2,38 s (første kall, inkl. oppvarming) | **0,14 s** |
| TTS totalt for hele svaret | 2,97 s | – |
| **Tid til første hørbare svar** | **5,33 s** | **2,93 s** |
| Avbrytelse | – | kuttet på 2,00 s ✅ |

Svaret fra LLM-en var korrekt norsk og inneholdt en brukbar handleliste, men uten hukommelse: på spørsmålet «hva var det jeg skulle kjøpe?» svarte den ærlig at den ikke visste det. Det er riktig oppførsel uten hukommelseslag – og en påminnelse om at hukommelse (fase 3) er det som gjør assistenten nyttig.

**Hva demoen beviser:** kjeden virker, avbrytelse virker, og latensen kan måles per ledd.
**Hva den ikke beviser:** at det føles som en samtale. 2,9 s til første lyd er for tregt, og det er LLM-en som er flaskehalsen.

### 3.8 Hva vi ikke fikk testet

| Ikke testet | Hvorfor | Konsekvens |
|---|---|---|
| Sanntidssamtale med mikrofon | Mikrofonopptak er ikke verifisert på denne maskinen; demoen er kjørt med tekst og WAV | Latens i reell samtale er ikke målt ende-til-ende med opptak |
| Avbrytelse med ekte lydutgang | Avbrytelsen er simulert på tidsstempel | Målet «avbrytelse innen 200 ms» er ikke verifisert |
| ZONOS3-Mini | Oppstrømsfeil, se §3.5 | Ukjent om den er raskere/bedre |
| VoxCPM2 + LLM + STT samtidig på 12 GB | Krever sekvensiell modellasting eller mer VRAM | Ukjent om Arc kan holde alle tre samtidig |
| Android på enhet | Ingen enhet koblet til i denne runden | Alt om telefonytelse er [D]/[A] |
| Familiebelastning (5 brukere) | Krever backend med kø | Ikke bygget |

---

## 4. Arkitektursammenligning A / B / C

Oppdraget ba om at tre arkitekturer skulle vurderes. Her er dommen basert på det vi faktisk målte og fant:

### A. Native speech-to-speech (lyd inn → lyd ut i én modell)

**Status: ikke mulig på norsk i dag.** Ingen åpen S2S-modell støtter norsk. Sophon-Realtime 4B (beste åpne duplex) er zh/en og krever 21 GB VRAM. Moshi/moshiko er engelsk/fransk. Haru-4B er engelsk + 8 språk uten skandinavisk. VibeVoice-Realtime er engelsk og legger inn en hørbar AI-advarsel i hver fil.

**Dom: forkastet for fase 1.** Ikke fordi det er dårlig, men fordi det ikke finnes på norsk. Bør revurderes hvis ZONOS3 eller en ny modell får norsk duplex.

### B. Modulær kaskade (STT → LLM → TTS, separat)

**Status: dette er det eneste som virker på norsk i dag.** Vi har bygget og kjørt kjeden. Målte komponenter:

- STT: nb-whisper-large, 17 s kaldslast, transkriberer 8 s lyd raskt nok **[M]**
- LLM: lokal Ollama, første token målt i demo **[M]**
- TTS: VoxCPM2 (RTF 1,46 på Arc, TTFA 0,24 s) eller Piper (RTF 0,054 på CPU) **[M]**

**Dom: anbefalt basis.** Svakheten er at hver lenke legger til latens, og at uttrykk må overføres fra LLM til TTS via tekst/prosodi-markører.

### C. Hybrid (rask talemotor + separat intelligent agent)

Dette er egentlig B med en bevisst arbeidsdeling: en liten, rask TTS/STT for samtaleflyten, og en større agent for hukommelse, verktøy og planlegging. Målingene peker tydelig i den retningen:

- Piper beviser at en CPU-TTS kan svare på 0,36 s uten GPU
- VoxCPM2 beviser at kvalitetsstemmen koster 6 GB VRAM og RTF 1,4
- En 12 GB GPU kan ikke ha begge *samtidig med* en 12B-LLM og en STT

**Dom: dette er den realistiske målarkitekturen.** Konsekvensen er et bevisst kompromiss: rask stemme i samtalen, kvalitetsstemme når setningen er kort nok, og en egen «fortell»-modus der litt ventetid er akseptabel.

---

## 5. Anbefalt teknisk arkitektur (forslag, ikke bestemt)

### 5.1 Arbeidsdeling mellom maskinene

```
[Telefoner]  Kotlin/Compose  ── Tailscale/QUIC ──┐
                                                 ▼
[Debian-server, alltid på]  auth · profiler · hukommelse · kø · planlegger · varsler
                                                 │  (intern, Tailscale)
                                                 ▼
[B580-maskin]  STT · LLM · TTS · embeddings · GPU-kø
```

Begrunnelse: serveren er alltid på og har ledig kapasitet; B580 kan sove og vekkes. Lette funksjoner (handleliste, påminnelser, oppgaver) skal **ikke** stoppe fordi GPU-maskinen er av – det er et eksplisitt krav, og det er mulig fordi disse dataene ikke trenger en språkmodell.

### 5.2 Stemmestakken – anbefaling per lag

| Lag | Anbefaling | Begrunnelse |
|---|---|---|
| VAD | Silero VAD (ONNX, CPU) | Lite, raskt, modent; kjører på server eller telefon |
| STT | **nb-whisper-large** (Apache-2.0) | Beste målte norske WER; 2,2 % mot large-v3s 6,8 % [D] |
| LLM | 8–9B med verktøybruk, Q4 (~5,5 GB) | Passer 12 GB sammen med TTS; norsk kvalitet er akseptabel, ikke fremragende |
| TTS (samtale) | **VoxCPM2** for uttrykk, **Chatterbox** hvis forståelighet og VRAM veier tyngre | Begge er norske og Apache/MIT. Chatterbox er målt raskere og lettere, men har ikke streaming og er arkivert oppstrøms. |
| TTS (fallback) | Piper `no_NO` | 0,36 s, 5,4 % WER, alltid tilgjengelig, ingen GPU |
| Embeddings | liten lokal modell (nomic-embed-text e.l.) | For semantisk hukommelse |

### 5.3 De tre kravene som må løses før noe annet

1. **Non-terminering.** Hver TTS-kall må ha et hardt token-budsjett og tidsavbrudd, og teksten må deles i setninger under ~10 sekunder. Uten dette kan en enkelt replikk låse samtalen i to minutter. Dette er målt, ikke teoretisk.
2. **Streaming med buffer.** TTFA er 0,24 s, men RTF er 1,46. Løsningen er å begynne avspillingen tidlig og buffere mens genereringen fortsetter – og å si ifra i UI-et når bufferen går tom, i stedet for å hakke.
3. **Kø og rettferdighet.** Med én GPU og fem familiemedlemmer må køen være ekte: posisjon, faktisk ventetid, kansellering og prioritering av korte samtaler foran tunge agentoppgaver.

### 5.4 Familie og kø (plan)

- Én delt modellinstans, **separate sesjoner og separate KV-cache-områder**. Ingen deling av kontekst mellom brukere.
- Prioriteringsklasser: `samtale` (høyest) > `tekst` > `bakgrunn` (agent, overvåking).
- Køstatus skal vises med **faktisk posisjon og målt gjennomsnittstid**, aldri oppdiktede tall.
- Tunge oppgaver skal kunne avbrytes og gjenopptas; de skal ikke blokkere interaktive forespørsler.
- Testkrav før dette kan kalles ferdig: fem samtidige profiler, én tale + to tekst, kansellering, frakobling mens man står i kø.

### 5.5 Offline på Android (plan)

- Modell: **Borealis 1B Q4_0** (~730 MB) som standard offline, eventuelt 4B på 12 GB-modeller. **Q4_0, ikke Q4_K_M** – KleidiAI har bare Q4_0/Q8_0-kjerner, og K-quants faller tilbake til generisk kode (målt 2,95× tregere prefill) **[D]**.
- 4 tråder pinnet til A78-kjernene, ikke 8 (målt +68 % gjennomstrømning og 42 % lavere energi) **[D]**.
- Funksjoner offline: tekstsamtale, handlelister, oppgaver, lokale kalenderdata. **Ikke** integrasjoner, hukommelsessøk mot server eller automatiserte handlinger.
- Synkronisering: idempotente operasjoner med klientgenererte ID-er, siste-skriver-vinner per felt, eksplisitt konfliktdialog når begge sider har endret samme objekt.

### 5.6 Sikkerhet og hukommelse (plan)

- **Hukommelse deles i fire lag:** strukturert (SQLite: oppgaver, lister, tillatelser), semantisk (embedding-indeks for samtaleutdrag), sesjonskontekst (KV-cache) og preferanser (nøkkel/verdi per bruker).
- Hver minneoppføring får **kilde, tidspunkt, relevans og utløpsdato**. Assistenten skal aldri dikte opp et minne – den skal vise kilden.
- **Tillatelser håndheves i backend**, ikke i systemprompten. Rollebasert: eier / voksen / barn / gjest, med eksplisitte handlingsrettigheter per integrasjon.
- **Alt eksternt innhold er upålitelig data.** E-post, nettsider og dokumenter skal aldri kunne instruere assistenten. Verktøykall valideres mot en hviteliste, og destruktive handlinger krever godkjenning uansett hva innholdet sier.
- Gjestemodus: muntlig påstand om identitet gir **ingen** utvidede rettigheter. PIN/biometri kreves for eierkontekst.

### 5.7 Kjente usikkerheter

| Usikkerhet | Hvorfor den betyr noe |
|---|---|
| Hvorfor 4080-kjøringen fikk en 130 s-hale og ikke B580 | Kan være tilfeldig sampling eller minnepress; påvirker om vi kan stole på gjennomsnittstall |
| Om VoxCPM2s norske uttale er god nok | WER 16,6 % er middels; bare lytting kan avgjøre om det er akseptabelt |
| ZONOS3-Mini ytelse | Kan være både raskere og bedre egnet for Arc/Android |
| Latenz i reell samtale | Vi har målt komponenter, ikke ende-til-ende med mikrofon og avspilling |
| B580 12 GB med STT + LLM + TTS samtidig | Vi har målt TTS alene (6,26 GB); summen er ikke testet |

---

## 6. Hva som er bygget (og hva som bare er skrevet)

| Ting | Status |
|---|---|
| Måleapparat for TTS (RTF, TTFA, VRAM, RAM) | **Bygget og kjørt** – `tools/bench_voxcpm.py`, `tools/bench_piper.py`, `tools/bench_chatterbox.py` |
| Objektiv forståelighetsmåling (WER med nb-whisper) | **Bygget og kjørt** – `tools/asr_wer.py` |
| Lydprøver og sammenligningsside | **Bygget og kjørt** – `samples/index.html` |
| XPU-patch for VoxCPM2 på Arc | **Bygget og kjørt** – `tools/b580-patch-xpu.ps1` |
| Fjernstyring av Arc-maskinen over SSH | **Bygget og brukt** – `tools/rwin.py`, `tools/get_tree.py` |
| Samtaledemo (STT → LLM → TTS med barge-in) | **Bygget og kjørt** med tekst og WAV som input; mikrofon og lydutgang er ikke verifisert – `tools/demo_conversation.py` |
| Premium Android-designkonsept | **Skrevet** – `docs/design/DESIGN.md`, `mockups.html` (konsept, ikke kode) |
| Backend, hukommelse, kø, tillatelser | **Ikke bygget** – bare planlagt |
| Android-app | **Ikke bygget** |

---

## 7. Reproduserbare installasjonsinstruksjoner

```powershell
# 1. RTX 4080-maskinen (forskningsplattform)
pwsh -File tools\setup-voice-env.ps1          # torch 2.11+cu128, voxcpm, faster-whisper
python tools\smoke_voxcpm.py                  # laster ned 9,5 GB, genererer én setning
python tools\bench_voxcpm.py --out samples\voxcpm2
python tools\asr_wer.py --samples samples\voxcpm2

# 2. Piper-baseline (CPU, ingen GPU)
python tools\bench_piper.py --out samples\piper

# 3. Arc B580 (Windows, 12 GB)
python tools\rwin.py b580 --put tools\setup-voice-env-b580.ps1 F:\nimay\setup-voice-env-b580.ps1
python tools\rwin.py b580 --script tools\setup-voice-env-b580.ps1     # torch 2.15.0+xpu
python tools\rwin.py b580 --script tools\setup-voice-env-b580-step2.ps1
python tools\rwin.py b580 --script tools\b580-patch-xpu.ps1           # XPU-patch i voxcpm
python tools\rwin.py b580 --wmi F:\nimay\b580-bench.ps1
python tools\get_tree.py b580 F:/nimay/samples/voxcpm2-b580 samples\voxcpm2-b580

# 4. Sammenligningssiden
python tools\make_compare_page.py
```

**Forutsetninger:** Python 3.11, NVIDIA-driver ≥ 621, Intel Arc-driver ≥ 32.0.101.8974, SSH aktivert på Windows-maskinen, `tools/hosts.json` med vertsadresser.

**Ikke gjort:** ingen eksisterende installasjon (OMP Bridge, PolyStrata, Desktop, Android-prosjekter, Docker-tjenester) er endret. Alt nytt ligger i `C:\Prosjekter\nimay-assistant` og `F:\nimay`.

---

## 8. Videre utvikling – og godkjenningspunktet

### Det som må skje før noe annet bygges

1. **Brukeren lytter til `samples/index.html` og velger stemme** – eller avviser alle. Dette er det obligatoriske godkjenningspunktet i fase 1.
2. Hvis VoxCPM2 godkjennes: løs non-terminering (token-budsjett, splitting, retry) og mål reell samtale med mikrofon.
3. Hvis den avvises: prøv ZONOS3-Mini via Vulkan-serveren, og deretter NB-AiLabs VoxCPM2-finjustering (gated, uverifisert) – den kan være bedre på norsk enn grunnmodellen.

### Foreslått rekkefølge etter godkjenning

| Fase | Innhold | Viktigste risiko |
|---|---|---|
| 2 | Sanntidssamtale: VAD, STT, LLM, TTS, barge-in, buffering | Latens og hakk |
| 3 | Backend: profiler, hukommelse, oppgaver, tillatelser, kø | Sikkerhet og datatap |
| 4 | Native Android (Kotlin/Compose) mot designkonseptet | At designet ikke tåler ekte enhet |
| 5 | Familie, gjestemodus, offline | Konflikter og lekkasje mellom brukere |
| 6 | Integrasjoner: SearXNG, e-post, Docker, kalender | Prompt injection, feil handling |
| 7 | QA, batteri, sikkerhet, signert APK | – |

---

## 9. Vedlegg

| Fil | Innhold |
|---|---|
| `research/01-tts-landskap.md` | Alle TTS-modeller, lisenser, norsk evidens |
| `research/02-s2s-og-sanntid.md` | Tale-til-tale-modeller og rammeverk |
| `research/03-arc-stack-stt-llm.md` | Intel Arc-stack, norsk STT, norske LLM-er |
| `research/04-android-offline-og-ui.md` | Android, offline-modell, premium-UI |
| `docs/design/DESIGN.md` | Designsystem med målte kontraster |
| `docs/design/mockups.html` | Fire skjermer, 360×780 dp, fungerer offline |
| `samples/index.html` | Lydprøvene, med WER og latens |
| `demo/corpus-no.json` | Testsettet |
| `tools/*.py` | Alt som er kjørt, er skriptet – ingenting er gjort for hånd |
