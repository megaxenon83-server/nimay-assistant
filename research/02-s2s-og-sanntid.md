# 02 — Tale-til-tale-modeller og sanntidsrammeverk for Nimay

**Prosjekt:** Nimay — lokal, norsk, familiebasert AI-assistent
**Dato for kartlegging:** 28. november 2026
**Forfatter:** forskningsassistent (subagent `s2s-research`)
**Status:** ren research. Ingenting er installert, lastet ned eller endret i eksisterende miljøer.

---

## 0. Leserveiledning: hvordan påstandene er merket

Hele rapporten skiller mellom tre nivåer av kunnskap. Merkene brukes konsekvent:

| Merke | Betyr | Eksempel |
|---|---|---|
| **[D]** | **Dokumentert** — står eksplisitt i model card, README, paper eller offisiell dokumentasjon. Kan siteres. | «Moshi har teoretisk latens 160 ms» står i model card. |
| **[M]** | **Målt** — noen har publisert faktiske målinger (utvikleren selv eller en tredjepart). Tallene er ikke våre. | Sophon 4B-Flash: 0,21 s til første lyd på RTX PRO 6000. |
| **[A]** | **Antatt** — min slutning fra arkitektur, filstørrelser eller analogier. **Ikke testet.** Må verifiseres før det bygges på. | «VoxCPM2 int8 vil sannsynligvis passe i 12 GB sammen med en 4B-LLM.» |

**Viktig forbehold:** Jeg har ikke kjørt en eneste modell. Alt om ytelse på *vår* maskinvare er **[A]**. Tall merket **[M]** er andres målinger på *deres* maskinvare.

En ekstra kategori er nødvendig: **påstander jeg ikke fikk bekreftet**. Der jeg mistenker at en kilde er generert søppelinnhold, sier jeg det eksplisitt i stedet for å gjengi tallet.

---

## 1. Oppsummering: hva er realistisk i dag for norsk full-duplex på 12 GB?

**Kort svar: ekte, natives norsk full-duplex tale-til-tale finnes ikke som åpen modell per november 2026. Det nærmeste man kommer er en kaskadert pipeline med norske komponenter, eller en engelsk full-duplex-modell som man godtar er engelsk.**

### De fem funnene som styrer alt annet

1. **Ingen åpen S2S-modell dokumenterer norsk.** Jeg har gått gjennom språklistene til alle relevante kandidater. De dekker engelsk, kinesisk, tysk, fransk, spansk, portugisisk, italiensk, japansk, koreansk, russisk, nederlandsk, dansk og svensk — men **ingen** av dem lister norsk. Ikke Moshi, ikke Qwen3-Omni, ikke Step-Audio 2, ikke MiniCPM-o, ikke Sophon, ikke Haru-4B, ikke PersonaPlex, ikke VoiceChat 11B. Se tabell 1 for dokumentasjon per modell. Dette er det viktigste enkeltfunnet i rapporten.

2. **«Moshi 2» finnes ikke.** Oppgaven ba meg undersøke Moshi 2. Jeg finner ingen utgivelse med det navnet — verken på Kyutais blogg (som går kronologisk til 20.11.2026), i Kyutais HF-organisasjon, eller i GitHub-repoet. Derimot finnes flere SEO-nettsteder som påstår at «Kyutai Moshi 2.0» er sluppet med 100 ms latens ([webturing.com.tr](https://webturing.com.tr/haber/kyutai-moshi-2-ve-yerel-sesli-yapay-zeka-modeli-cihaz-ici-devrim/), [ailaunchwatch.com](https://ailaunchwatch.com/ai-tools/kyutai-moshi-2-voice)). Disse har samme kjennetegn som automatisk generert innhold: ingen primærkilde, ingen repo-lenke, ingen vekter. **Behandle «Moshi 2» som ikke-eksisterende til noen viser meg en commit.** Kyutais faktiske 2026-arbeid på tale er noe helt annet (se §7.2).

3. **«Full-duplex» er tre forskjellige ting, og bare én av dem er ekte.** Dette er den viktigste begrepsavklaringen i hele rapporten, og den som oftest går galt i markedsføring:
   - **Nivå A — ekte full-duplex (kontinuerlig, frame-synkron):** modellen spiser brukerlyd *og* produserer egen lyd i samme takt, hele tiden, også mens brukeren snakker. Avbrytelse er ikke en hendelse noen oppdager — modellen hører den bare. Moshi, PersonaPlex, Haru-4B, VoiceChat 11B, Sophon.
   - **Nivå B — halv-duplex med rask tur-deteksjon:** modellen venter til en VAD/turmodell sier «ferdig», så svarer den. «Avbrytelse» implementeres ved at orkestratoren kutter avspilling og starter på nytt. Qwen3-Omni, Step-Audio 2, MiniCPM-o (delvis), VibeVoice.
   - **Nivå C — kaskade (STT → LLM → TTS):** tre modeller i rekke. Full-duplex-følelsen må *simuleres* av rammeverket. Pipecat, LiveKit, Unmute.

   For en familieassistent er det **Nivå C som er realistisk i 2026**, fordi det er det eneste nivået der den norske komponenten finnes. Prisen er at barge-in blir en orkestrator-oppgave, ikke en modelegenskap.

4. **12 GB er nok til Nivå C, men bare så vidt — og ikke med alt lastet samtidig.** Regnestykket er i §10. Kort versjon: norsk STT (~1–1,5 GB) + norskkapabel LLM i int4 (~3–6 GB) + norsk TTS (~2–4 GB int8) lander på 8–11 GB. Det er gjennomførbart, men det finnes ikke slark for en 8B-LLM *og* en 2B-TTS i bf16 samtidig.

5. **Norsk TTS er plutselig løst — i juli 2026.** Dette er den gode nyheten og den som gjør hele anbefalingen mulig. `openbmb/VoxCPM2` (Apache-2.0, 2B, 48 kHz, ~8 GB, streaming-API) lister **norsk** blant 30 språk, og Nasjonalbibliotekets AI-lab har fin-tunet den på to Oslo-stemmer: `NbAiLab/nb-tts-voxcpm2-voices-2607`, med en offentlig demo. For ett år siden fantes ikke dette. Se §9.

### Hva jeg ville sagt til familien

> Vi kan bygge en norsk assistent som lytter, svarer og kan avbrytes midt i en setning — men den blir satt sammen av tre modeller, ikke én. Den vil føles nesten som en samtale, men den vil ikke ha den «jeg hører deg mens du snakker»-kvaliteten til Moshi. Skal vi ha den ekte følelsen, må vi enten godta engelsk, eller forske på å lære opp en modell på norsk — og det er et forskningsprosjekt, ikke en konfigurasjonsoppgave.

---

## 2. Tabell 1 — tale-til-tale-modeller (native S2S / omni)

Forkortelser: **FD** = full-duplex-nivå (A/B/C, se §1). **Første lyd** = dokumentert eller målt tid fra brukeren slutter å snakke til første lydframe. **12 GB?** = passer modellen i 12 GB VRAM i en realistisk kvantisering.

| Modell | Utgitt | Størrelse | Lisens | Norsk? | FD | Første lyd | VRAM | Backend | 12 GB? |
|---|---|---|---|---|---|---|---|---|---|
| **kyutai/moshiko-pytorch-bf16** (Moshi) | 2024-09-11 | ~7B + Mimi | CC-BY-4.0 | **Nei** (en) | **A** | 160 ms teori / 200 ms praksis **[D]** | bf16 ~14–16 GB; q8 ~7,5 GB **[A]** | PyTorch CUDA, Candle (CUDA/CPU), MLX, Rust-server | **Ja, som q8** |
| kyutai/moshika (flere varianter) | 2024-09-17 | ~7B | CC-BY-4.0 | **Nei** (en) | **A** | som Moshi | som Moshi | som Moshi | Ja, q8 |
| kyutai/moshika-rl-seamless | 2026-06-02 | ~7B | **CC-BY-NC-4.0** | **Nei** (en) | **A** | ikke oppgitt | som Moshi | moshi | Ja, men **ikke kommersielt** |
| kyutai/moshika-rag-pytorch-bf16 | 2026-03-19 | ~7B | CC-BY-4.0 | **Nei** (en) | **A** | ikke oppgitt | som Moshi | moshi | Ja, q8 |
| **adventists-ai/Sophon-Realtime-32B-Tag** | 2026-11-13 | 32B + TTS | Apache-2.0 | **Nei** (zh, en) | **A** | ~0,6 s **[M]** | ~55 GB **[D]** | vLLM-Omni (CUDA) | **Nei** |
| **adventists-ai/Sophon-Realtime-32B-Flash** | 2026-11-13 | 32B + TTS | Apache-2.0 | **Nei** (zh, en) | **A** | **0,31 s** median **[M]** | ~55 GB **[D]** | vLLM-Omni | **Nei** |
| **adventists-ai/Sophon-Realtime-32B-E2E** | 2026-11-13 | 32B + 350M talker | Apache-2.0 | **Nei** (zh, en) | **A** | ~0,25 s **[M]** | ~55 GB **[D]** | egen / vLLM-Omni | **Nei** |
| **adventists-ai/Sophon-Realtime-4B-Flash** | 2026-11-16 | 4B + TTS | Apache-2.0 | **Nei** (zh, en) | **A** | **0,21 s** **[M]** | **~21 GB** **[D]** | vLLM-Omni | **Nei** |
| Sophon-Realtime-4B-Tag / -E2E | 2026-11-16 | 4B | Apache-2.0 | **Nei** (zh, en) | **A** | 0,4 / 0,31 s **[M]** | ~27 / ~31 GB **[D]** | vLLM-Omni | **Nei** |
| **Qwen/Qwen3-Omni-30B-A3B-Instruct** | 2025-09-20 | 30B MoE (3B aktive) | Apache-2.0 | **Nei** — 119 tekstspråk, 19 tale-inn, 10 tale-ut; **ingen av listene har norsk** **[D]** | **B** | ikke oppgitt | bf16 ≳60 GB; FP8 ~33 GB **[A]** | transformers, vLLM-Omni, flash-attn (CUDA) | **Nei** |
| **Qwen/Qwen2.5-Omni-7B** | 2025-03-22 | 7B | Apache-2.0 | **Nei** — tale ut er en/zh **[D]** | **B** | ikke oppgitt | bf16 31 GB (15 s video, **[D]**); AWQ/GPTQ-Int4 ~7–8 GB **[A]** | transformers, vLLM; CUDA | **Ja, int4** |
| microsoft/VibeVoice-Realtime-0.5B | 2025-08 | 0,5B | MIT, men «research only» **[D]** | **Nei** — en + 9 uoffisielle (ikke no) | **C** (ren TTS) | **~300 ms** **[D]** | <2 GB | transformers, CUDA | Ja |
| microsoft/VibeVoice-ASR (7B) | 2026 | 7B | MIT | 50+ språk, norsk ikke bekreftet **[A]** | – (ASR) | – | ~16 GB bf16 | – | Nei (bf16) |
| stepfun-ai/Step-Audio-2-mini | 2025-07 | ~8B | Apache-2.0 | **Nei** (en, zh, yue, ja, ar) **[D]** | **B** | ikke oppgitt | bf16 ≳16 GB **[A]** | PyTorch + CUDA | Nei uten kvantisering |
| zai-org/glm-4-voice-9b | 2024-12 | 9B | «other» (sjekk før bruk) | **Nei** (zh, en) **[D]** | **B** | ikke oppgitt | bf16 ~18 GB | transformers, CUDA | Nei uten int4 |
| openbmb/MiniCPM-o-2_6 | 2025-01 | 8B | Apache-2.0 | **Nei** — «bilingual … English and Chinese» **[D]** | **A/B** (TDM) | ikke oppgitt | int4 **~7 GB (7,6 GB)** **[D]** | transformers, llama.cpp, vLLM, ollama | **Ja, int4** |
| Baichuan-Omni-1.5 | 2025-01 | ~7B | sjekk | **Nei** (zh, en) **[D]** | B | ikke oppgitt | ~14 GB bf16 | CUDA | Nei uten int4 |
| Ichigo (homebrew) | 2024–25 | 7–8B | sjekk | **Nei** (en) | B | – | ~14 GB | CUDA | Nei |
| Llama-Omni | 2024-09 | 8B | sjekk | **Nei** (en) | B | ~226 ms **[M]** | ~15 GB | CUDA | Nei |
| Freeze-Omni | 2024-12 | 7B | sjekk | **Nei** (en, zh) | A/B (VAD-styrt) | ikke oppgitt | ~14 GB | CUDA | Nei |
| si-pbc/**hertz-dev** | 2024-10 | 8,5B | Apache-2.0 | **Nei** (en) | **A** | ikke oppgitt | ~17 GB bf16 | CUDA | Nei uten kvantisering |
| **nvidia/personaplex-7b-v1** | **2026-01-15** | 7B (Moshi-ark.) | NVIDIA Open Model License | **Nei** — «English-only» **[D]** | **A** | ~112 ms/step **[M]** | int8: **~12,1 GB** / 8-bit ~9,5 GB **[M]** | moshi (CUDA), ONNX | **Ja, tight** |
| **nvidia/NVIDIA-NemotronLabs-VoiceChat-11B** | **2026-07-29** | 11B | openmdw-1.1 | **Nei** (en) **[D]** | **A** | ~450 ms tur-taking **[M]** | bf16 ~22 GB; GGUF/MLX 4-bit finnes | vLLM, GGUF, MLX | Nei uten 4-bit **[A]** |
| **higurashi-ai/Haru-4B** | **2026-11-12** | 4B (Qwen3.5-4B) | **Apache-2.0** | **Nei** — 9 språk, ingen skandinavisk **[D]** | **A** (7,5 Hz / 133 ms) | 34 ms/step (RTX 2080 Vulkan, Q8) **[M]** | F16 10,6 / **Q8 6,6** / Q4 4,5 GB **[D]** | PyTorch, MLX, **speech.cpp (Vulkan/CPU)**, vLLM-Omni | **Ja** |
| *(referanse)* GPT-4o Realtime, Gemini Live | – | – | Proprietær | Ja (norsk) | A | ~300–800 ms | – | sky | – |

### Hva tabellen sier når man leser den på langs

- **Kolonne «Norsk?» er nesten tom.** Bare proprietære skymodeller har norsk. Blant åpne modeller er det *ingen*.
- **Kolonne «12 GB?» har fire grønne felt:** Moshi q8, Qwen2.5-Omni int4, MiniCPM-o int4, PersonaPlex int8, Haru-4B. Alle fem er engelske (Qwen/MiniCPM: en+zh).
- **De beste full-duplex-modellene er de som ikke passer.** Sophon 32B (beste «hjerne», VoiceBench 82,8) trenger 55 GB. Sophon 4B — den eneste som er i nærheten av forbruker-GPU — trenger 21 GB.
- **Haru-4B er den eneste ekte full-duplex-modellen som både passer i 12 GB og har bred backend-støtte.** Men den er en *base-modell for forskning*, ikke en assistent: «it is not a reliable source of facts, does not follow instructions as an assistant does, and breaks easily» **[D]**.

---

## 3. Tabell 2 — norske byggeklosser (for kaskaden)

Disse er ikke S2S-modeller, men de er grunnen til at Nivå C er mulig på norsk.

| Komponent | Repo | Utgitt | Størrelse | Lisens | Norsk? | Merknad |
|---|---|---|---|---|---|---|
| **NB-Whisper** (tiny→large) | `NbAiLab/nb-whisper-{tiny,base,small,medium,large}` | 2024 (v1) | 39M–1,55B | **Apache-2.0** **[D]** | **Ja** — nb, nn, en **[D]** | 66 000 t trening; Whisper-large-v3-basert. GGML/q5-filer finnes → kjører på CPU/Vulkan. |
| NB-Whisper Large Distil Turbo | `NbAiLab/nb-whisper-large-distil-turbo-beta` | 2025 | 756M | Apache-2.0 **[A]** | Ja | 1,55B → 756M. **Dette er den interessante for sanntid** — halv størrelse, samme familie. |
| **VoxCPM2** | `openbmb/VoxCPM2` | 2026 | 2B | **Apache-2.0, «free for commercial use»** **[D]** | **Ja — «Norwegian» i 30-språkslisten** **[D]** | 48 kHz, streaming-API (`generate_streaming`), ~8 GB VRAM, RTF ~0,30 (4090) / ~0,13 (Nano-vLLM) **[D]** |
| **NB-TTS VoxCPM2** | `NbAiLab/nb-tts-voxcpm2-voices-2607` | **2026-07** | 2B | ikke verifisert (repo gated) | **Ja** — fin-tunet på to Oslo-stemmer **[D]** | 48 kHz, mannlig + kvinnelig stemme. Demo: [Space «Opplest»](https://huggingface.co/spaces/NbAiLab/nb-tts-voxcpm2-voices-2607-demo) (A10G, Nano-vLLM). |
| Silero VAD | `snakers4/silero-vad` | v6.2 | ~2 MB | MIT | Språkagnostisk | ~220–240 µs per chunk på CPU **[M]**; ONNX. |
| Kyutai STT/TTS (DSM) | `kyutai/stt-1b-en_fr`, `stt-2.6b-en`, `tts-1.6b-en_fr` | 2025 | 0,75–2,6B | CC-BY-4.0 | **Nei** (en/fr) | Vurdert og forkastet for norsk, men se §7.3 om *arkitekturen*. |
| Kyutai Pocket TTS | `kyutai/pocket-tts` | 2025-12-29 | 18M–2B | CC-BY-4.0 | **Nei** (en, fr, de, es, pt, it) **[D]** | CPU-vennlig, 6 språk fra 2026-05. Ingen norsk. |

**Merk om NB-TTS:** repoet er «gated» — jeg fikk 401 på både model card og API. Det jeg vet er dokumentert via demoen: VoxCPM2-checkpoint, to Oslo-stemmer, 48 kHz, A10G, Nano-vLLM. Lisens, vektfilstørrelse og kommersielle vilkår **må avklares før bruk i et produkt**. Se §14.

---

## 4. Tabell 3 — rammeverk for sanntid

| Rammeverk | Rolle | Avbrytelse (barge-in) | AEC / ekkokansellering | Streaming STT/TTS | Modenhet | Passer Nimay? |
|---|---|---|---|---|---|---|
| **Pipecat** | Python-orkestrering, pipeline av tjenester | **Ja** — `InterruptionFrame` kutter køen; VAD-basert | **Nei, ikke egen AEC** — men integrasjoner: **Krisp Viva**, Koala, ai-coustics, RNNoise **[D]** | Ja, mange STT/TTS + S2S | **Høy** — stort økosystem, CLI, sky, klient-SDK-er for JS/React/Swift/Kotlin/C++/ESP32 **[D]** | **Ja — førstevalg** |
| **LiveKit Agents** | WebRTC-basert agentrammeverk | **Ja** — «adaptive interruption handling» + tur-detektor + Silero-plugin **[D]** | **Ja, i klienten** (WebRTC AEC) + Krisp støyisolering (hosted) **[D]** | Ja | **Meget høy** — produksjonsmoden, telemetri, agent-server | Ja, men drar inn LiveKit-server |
| **moshi-server** (Rust) | Server for Moshi/DSM-modeller | **Innebygd i modellen** (Nivå A) — ingen detektor | Nei (må håndteres i klient) | Ja, websocket | Middels — fungerer, men CUDA/`cargo install --features cuda` **[D]** | Bare hvis vi velger Moshi-linjen |
| **Speaches** | OpenAI-kompatibel tale-server | Nei (server, ikke orkestrator) | Nei | **Ja** — SSE-streaming + Realtime-WebSocket **[D]** | Middels–høy | **Ja, som STT/TTS-backend** |
| **WhisperLive** | Websocket-streaming av Whisper | Nei | Nei | Ja (STT) | Middels | Ja, som STT-alternativ |
| **Silero VAD** | VAD-komponent | Byggekloss | Nei | – | **Meget høy** (bransjestandard) | **Ja, alltid** |
| **TEN framework** | Agora-drevet agentrammeverk | **Ja** — TEN Turn Detection for full-duplex **[D]** | Via Agora RTC (sky) | Ja | Middels; tett knyttet til Agora | Nei — skyavhengighet |
| **RealtimeVoiceChat** (KoljaB) | Selvstendig demo: websocket + faster-whisper + Kokoro/Orpheus | Ja (egen tur-deteksjon) | Nei | Ja | Lav–middels (enkeltprosjekt) | **Nei som rammeverk**, men nyttig som referanseimplementasjon |
| **Unmute** (Kyutai) | Referansearkitektur: STT+LLM+TTS over websocket, Docker Compose | Ja | Nei (klient) | Ja | Middels — krever 3 GPU-er i dokumentert oppsett **[D]** | Nei, men **les arkitekturen** |

---

## 5. Hva «full-duplex» faktisk krever — teknisk

For at en samtale skal føles avbrytbar, må fire ting være på plass. Det er verdt å se at bare den første er en *modell*-egenskap:

1. **Modellen (eller orkestratoren) må kunne stoppes innen ~200 ms.** Moshi klarer dette fordi den genererer i 80 ms-frames og hører brukeren i samme frame. En kaskade klarer det bare hvis TTS-en kan avbrytes midt i en syntese og avspillingsbufferen tømmes.
2. **Ekkokansellering (AEC).** Uten AEC hører mikrofonen assistentens egen stemme og tror brukeren avbryter. Dette er den vanligste årsaken til at hjemmelagde taleassistenter «avbryter seg selv». Løses normalt i klienten (WebRTC), ikke i modellen.
3. **Tur-taking.** Når er brukeren ferdig? Moshi slipper problemet (den bare fortsetter). En kaskade trenger enten VAD + stillhetsterskel, eller en semantisk turmodell. Sophon gjør dette elegant: den spør sin egen LLM «har brukeren snakket ferdig?» og leser sannsynligheten for svaralternativ A–D, med en terskel som faller jo lengre pausen varer **[D]** (0,2 s pause → terskel 0,95; 2,0 s → 0,25). Det er en *mye* bedre mekanisme enn ren stillhetsterskel, og den kan kopieres i en kaskade.
4. **Back-channel («mm-hm»).** Ekte samtaleflyt lar assistenten gi korte lyder mens brukeren snakker. Sophon har dette som egen funksjonalitet **[D]**. Ingen kaskade gjør dette godt uten å bygges spesielt.

**Konsekvens for Nimay:** barge-in i en kaskade er et *rammeverksproblem* (Pipecat/LiveKit + AEC), ikke et modellproblem. Det er fullt løsbart, men det er der prosjektet vil bruke mest tid, og det er der det vil feile på familiehardware med høyttaler og mikrofon i samme rom.

---

## 6. VRAM-regnestykket for 12 GB

Forutsetning: 12 GB VRAM, ett kort. **[A]** for alle tall i denne seksjonen — de er utledet fra filstørrelser, ikke målt.

| Konfigurasjon | STT | LLM | TTS | Sum | Vurdering |
|---|---|---|---|---|---|
| **A. Trygg kaskade** | NB-Whisper small/medium int8 ~0,5–1,0 GB | 4B int4 ~2,5–3,0 GB + KV ~0,5 GB | VoxCPM2 int8 ~4 GB | **~8–9 GB** | **Gjennomførbart.** Kvalitetsrisiko ligger i LLM-en. |
| **B. Ambisiøs kaskade** | NB-Whisper large-distil-turbo ~1,5 GB | 7–8B int4 ~5–6 GB | VoxCPM2 int8 ~4 GB | **~11–12 GB** | **For tight.** Ingen slark til KV-cache-vekst eller Windows-desktop. |
| **C. Deltakelse ved bytte** | lastes ved behov | | | ~4–6 GB om gangen | Fungerer, men første lyd blir sekunder. Ikke en samtale. |
| **D. Moshi q8 (Nivå A)** | – | – | – | ~7,5 GB q8 / ~14 GB bf16 | Eneste ekte full-duplex som passer, men **engelsk**. |
| **E. Haru-4B Q8 (Nivå A)** | – | – | – | **6,6 GB fil / ~6,9 GB bruk** **[M]** | Passer komfortabelt. **Engelsk + 8 andre, ikke norsk.** |
| **F. Sophon 4B** | – | – | – | **21 GB** **[D]** | **Passer ikke.** |
| **G. PersonaPlex int8** | – | – | – | **~12,1 GB** **[M]** | Passer *nesten*; ingen plass til noe annet. Engelsk. |

**Viktig nyanse:** Windows med skjerm tilkoblet kortet spiser typisk 0,5–1,5 GB VRAM. På en 12 GB-machine bør man regne 11 GB som reelt budsjett. Det gjør konfigurasjon B umulig og A stram.

---

## 7. Per-modell-notater med kilder

### 7.1 Kyutai-linjen

**`kyutai/moshiko-pytorch-bf16` — Moshi**
HF: https://huggingface.co/kyutai/moshiko-pytorch-bf16 · GitHub: https://github.com/kyutai-labs/moshi

- **Utgitt** 11.09.2024. **Størrelse** ~7B (Helium-backbone + depformer) + Mimi-codec. **Lisens CC-BY-4.0** — kommersiell bruk tillatt med attribusjon **[D]**.
- **Norsk: nei.** Model card: «Language(s) (NLP): English» **[D]**. Hele treningsdataen er engelsk tale. Det finnes community fin-tunes på japansk (`llm-jp/llm-jp-moshi-v1.1-base`), tysk LoRA (`chtugha/moshi-german-lora`), hebraisk (`dm15/moshi-hebrew-v3`), italiensk (`goodman117/moshi-ita-A2`) og hinglish (`Ranjit/moshiko-kame-hinglish-ft-exp`) — **men ingen norsk**. At japanske forskere måtte fin-tune på nytt er i seg selv et bevis på at modellen ikke generaliserer til nye språk.
- **Full-duplex: Nivå A, ekte.** Moshi modellerer to lydstrømmer parallelt — en for seg selv, en for brukeren — og slipper dermed eksplisitte turer. «Inner monologue» gir teksttokens som prefiks til lydtokens. Avbrytelse krever ingen VAD: brukerens stemme er bare en annen strøm modellen betinger på **[D]**.
- **Latens:** «theoretical latency of 160ms, 200ms in practice» **[D]**. Frame = 80 ms (Mimi, 12,5 Hz) **[A]**.
- **VRAM:** bf16 ~14–16 GB **[A]**; `kyutai/moshiko-candle-q8` (GGUF) ~7,5 GB **[A]**.
- **Backend:** PyTorch (CUDA/MPS), Candle (CUDA/CPU/Metal), MLX (Apple), Rust-server (`moshi-server`). **Ingen XPU/SYCL** — ingen Intel Arc-sti **[D]** utover CPU.
- **Hybrid?** Nei, lukket ende-til-ende for verktøy. **Men** `kyutai/moshika-rag-pytorch-bf16` (19.03.2026) legger til asynkron RAG mot en tekst-LLM, dokumentert i [MoshiRAG-bloggen 30.04.2026](https://kyutai.org/blog/2026-04-30-moshi-rag/) **[D]**. Det er den eneste offisielle «hybrid»-mekanismen i Moshi-familien.
- **Kvalitet engelsk:** VoiceBench 29,5 **[D]** (sitert i Sophon-kortet). Det er *lavt* — Moshi er en samtale-modell, ikke en kunnskapsmodell. Dette tallet alene bør avskrekke fra å bruke Moshi som «hjernen» i Nimay.

**`kyutai/moshika-*`**
Samme arkitektur; variant med åtte codebooks for brukerstrømmen (bedre lydforståelse) **[A]**. Samme språkbegrensning (en). Interessant detalj: `moshika-rl-seamless` (02.06.2026) er RL-post-trent på `facebook/seamless-interaction` for bedre interaktivitet — **men lisensen er CC-BY-NC-4.0, altså ikke kommersiell** **[D]**. Bloggen [«Post-training speech models for better interactivity» (10.06.2026)](https://kyutai.org/blog/2026-06-10-interactivity/) beskriver arbeidet.

**`kyutai/mimi`** — codec, ikke S2S. CC-BY-4.0, 24 kHz, 12,5 Hz frame **[D]**. Brukes som byggekloss; verd å merke seg at Haru-4B bruker **VibeVoice**-codec, ikke Mimi.

### 7.2 Kyutai 2026: hva de faktisk gjorde (og ikke gjorde)

Kyutais blogg, kronologisk til 20.11.2026 ([kyutai.org/blog](https://kyutai.org/blog)) **[D]**:

| Dato | Utgivelse | Relevant for Nimay? |
|---|---|---|
| 2026-11-20 | AURA — audio-drevne streaming-avatarer | Nei (video) |
| 2026-10-20 | Pocket TTS ned til 1,9M parametre | Nei (CPU-TTS, ikke norsk) |
| 2026-06-10 | RL-post-trening for interaktivitet (moshika-rl-seamless) | Ja, som **metode** — ikke som modell |
| 2026-05-04 | Pocket TTS: seks språk (en, fr, de, es, pt, it) | Nei |
| 2026-04-30 | MoshiRAG | Ja, som **mønster** for hybrid |
| 2026-02-12 | Hibiki-Zero: samtidig tale-til-tale-oversettelse, fire språk | Nei (oversettelse) |
| 2025-07-03 | Kyutai TTS + **Unmute** åpnet | Ja, som **referansearkitektur** |

**Det finnes ingen Moshi 2.** Det finnes heller ingen ny Kyutai-modell med flere språk i tale-til-tale. Kyutai har beveget seg mot kaskade (Unmute/DSM), TTS, og andre modaliteter. Det er en strategisk observasjon: **den ledende full-duplex-forskningslabben har selv gått til kaskade for produkter.**

**Unmute** (https://github.com/kyutai-labs/unmute) er verdt å studere som arkitektur: websocket-frontend → backend → separat STT-server, LLM-server (vLLM) og TTS-server, alle som egne tjenester. Dokumentasjonen sier de kjører de tre på *separate GPU-er* **[D]** — altså ikke et 12 GB-oppsett, men tjenestedelingen er lærerik.

### 7.3 Delayed Streams Modeling (DSM) — den viktigste *ideen* fra Kyutai

Repo: https://github.com/kyutai-labs/delayed-streams-modeling · Paper: [arXiv:2509.08753](https://arxiv.org/abs/2509.08753)

Dette er ikke en modell Nimay kan bruke direkte (alle DSM-modeller er en/fr), men det er den mest relevante **oppskriften** i hele rapporten:

- DSM formaliserer strømmende X-til-Y for X,Y ∈ {tale, tekst} med en **forsinkelse** man velger per oppgave **[D]**.
- `kyutai/stt-1b-en_fr` har **0,5 s forsinkelse og en semantisk VAD**; `stt-2.6b-en` har 2,5 s **[D]**.
- Samme teknikken gjør at én modell kan være STT, TTS eller oversettelse. Det er derfor Kyutai kunne lage Hibiki av Moshi.
- **Implikasjon for Nimay:** hvis vi noen gang skal trene norsk S2S, er DSM-oppskriften (init fra en tekst-LLM, delay-trening, semantisk VAD) den mest sannsynlige veien — ikke å fin-tune Moshi. Men det er forskning, ikke konfigurering.

### 7.4 Sophon-Realtime (adventists-ai) — teknisk sett det beste, praktisk sett uaktuelt

HF: [32B-Flash](https://huggingface.co/adventists-ai/Sophon-Realtime-32B-Flash) · [4B-Flash](https://huggingface.co/adventists-ai/Sophon-Realtime-4B-Flash) · GitHub: https://github.com/adventists-ai/sophon-realtime

**Hva det er:** ett vLLM-Omni-model-oppsett der en «thinker» hører brukeren direkte, bestemmer turer, skriver svar med lydtagger (`[laughter]`, `[cough]`, `[sigh]`, `<strong>`), og en «talker» snakker mens teksten skrives **[D]**.

**Familien (v1.2.0, 13.11.2026):**

| Bygg | Snakker slik | NVV-SuperBench (en/zh) | Første lyd | Brukere per 80 GB |
|---|---|---|---|---|
| 32B-Tag | ekspressiv TTS som *utfører* taggene | **0,80 / 0,86** | ~0,6 s | 16 |
| 32B-Flash | lettere TTS, samme taggete tekst | 0,63 / 0,77 | **0,31 s** | **40** |
| 32B-E2E | 350M talker, kontinuerlige vektorer | 0,75 / 0,85 | **~0,25 s** | 16 |
| 4B-Tag | som over, 4B-hjerne | FDB v1.0 94,3 | 0,4 s | – |
| 4B-Flash | som over | FDB v1.0 87,7 | **0,21 s** | – |
| 4B-E2E | som over | FDB v1.0 92,3 | 0,31 s | – |

**Styrker [D]:**
- **Ekte full-duplex med dokumentert barge-in:** «It listens the whole time you talk and drafts its reply as you go; it picks up when you stop, stops when you cut in, and keeps going when you just say “mm-hm”.»
- **Best «hjerne» blant åpne full-duplex-modeller:** VoiceBench 82,8, Big Bench Audio 81,8 %, paralingvistisk 48,6 (#1, foran Qwen3-Omni 44,6 og «Gemini 3.8 Flash» 46,9).
- **Verktøy:** Full-Duplex-Bench v3 tool calling Pass@1 48 %, og en «Live mode» som er OpenAI GPT-Live-kompatibel — altså **hybrid er mulig og dokumentert**.
- **Lisens: Apache-2.0 for både kode og vekter** — kommersielt OK.
- **Zero-shot stemmekloning** fra 3–10 s, uten restart.

**Hvorfor den likevel er uaktuell:**
- **VRAM: ~55 GB (32B) / ~21 GB (4B)** **[D]**. Ingen av dem går i 12 GB. 4B er nesten dobbelt av budsjettet.
- **Språk: `zh`, `en` — og bare det.** Model card-metadataen lister kun disse to. System-prompten og stemmene (`chelsie`, `brand`) er en/zh. **Ingen norsk, ingen skandinavisk.** Dette er den harde stopperen.
- **Backend: vLLM-Omni 0.30, Python 3.12, CUDA.** Kernels kompileres ved første oppstart (10 min) **[D]**.

**Ekstremt nyttig bieffekt:** Det finnes en tredjeparts **SYCL-port** av Sophon-Flash — `nextsycl` (`github.com/maxfridbe/nextsycl`, `docs/ports/sophon-realtime.md`). Den er den mest detaljerte uavhengige målingen av Sophon som finnes, og den bekrefter:
- q4 på to Intel-kort: **27,4 GiB planlagt minne** for 32B; hjerne alene 21,6 GiB ved 2K kontekst **[M]**.
- Første lyd etter brukerens siste ord: **~3,2 s på ett kort**, **~1,5 s** når hjerne og talker er på hvert sitt kort **[M]**.
- Barge-in, verktøykall og stemmekloning fungerer i porten **[M]**.
- **Det bekrefter at Sophon-arkitekturen er portabel til Intel**, men også at 12 GB er håpløst: selv q4 trenger 21,6 GiB for hjernen alene.

### 7.5 Qwen Omni-serien

**`Qwen/Qwen3-Omni-30B-A3B-Instruct`** (20.09.2025), HF: https://huggingface.co/Qwen/Qwen3-Omni-30B-A3B-Instruct

- **Lisens Apache-2.0** (`license: other`, `license_name: apache-2.0`) **[D]**.
- **Språk [D]:** 119 tekstspråk, **19 tale-inn**: engelsk, kinesisk, koreansk, japansk, tysk, russisk, italiensk, fransk, spansk, portugisisk, malayisk, **nederlandsk**, indonesisk, tyrkisk, vietnamesisk, kantonesisk, arabisk, urdu. **10 tale-ut:** engelsk, kinesisk, fransk, tysk, russisk, italiensk, spansk, portugisisk, japansk, koreansk.
  → **Norsk er ikke i noen av listene.** Merk at nederlandsk er i tale-inn men ikke tale-ut — det viser at listene er reelle begrensninger, ikke markedsføring.
- **Full-duplex: Nivå B.** «Real-time Audio/Video Interaction: Low-latency streaming with natural turn-taking and immediate text or speech responses» **[D]**. Tur-taking, ikke kontinuerlig duplex. Avbrytelse må håndteres av serveringslaget.
  - Det finnes tredjeparts forsøk på å legge full-duplex *oppå* Qwen3-Omni: «Awaken Full Duplex» (avera-labs) rapporterer 53 % groundedness på InteractionBench mot Freeze-Omni 35 %, og at den stopper og svarer raskere etter avbrytelse enn Freeze-Omni og Moshi **[M]**. Det viser at Nivå A kan bygges på Nivå B — men det er et forskningsprosjekt.
- **VRAM [A]:** 30B-A3B i bf16 ~60 GB+; FP8 ~33 GB. `disable_talker()` sparer ~10 GB **[D]** men fjerner tale.
- **Backend:** transformers (krever flash-attn for praktisk hastighet), vLLM-Omni. **CUDA.** Intel Arc: nei.

**`Qwen/Qwen2.5-Omni-7B`** (22.03.2025) — den eneste Qwen-varianten som *kan* passe i 12 GB.

- Apache-2.0 **[D]**. Det finnes **AWQ** (`Qwen2.5-Omni-7B-AWQ`) og **GPTQ-Int4** offisielt **[D]** → ~7–8 GB **[A]**. Det er den eneste omni-modellen med offisiell 4-bit og tale-ut som passer budsjettet.
- **Men:** tale-ut er **engelsk + kinesisk** (stemmer Chelsie/Ethan; Seed-TTS-eval kun zh/en) **[D]**. Norsk tale-ut finnes ikke.
- **VRAM-dokumentasjon [D]:** bf16 med flash-attn: 31,11 GB for 15 s video, 41,85 GB for 30 s. Det er *med* video; ren lyd er lavere **[A]**, men bf16 er uansett utenfor rekkevidde.
- **Nivå B**, ikke full-duplex.

**Vurdering:** Qwen2.5-Omni-7B int4 er den mest fristende «alt-i-ett»-modellen som passer i 12 GB. Den faller på norsk tale-ut. Hvis Nimay kan akseptere engelsk/kinesisk uttale, er den et reelt alternativ — men det kan den neppe.

### 7.6 Microsoft VibeVoice

- **`microsoft/VibeVoice-Realtime-0.5B`** — **ren TTS, ikke S2S** **[D]**. MIT-lisens, men kortet sier eksplisitt «limited to research purposes» og «We do not recommend using VibeVoice in commercial or real-world applications» **[D]**.
- **~300 ms til første hørbare lyd** **[D]**. Frame-rate 7,5 Hz (akustisk tokenizer) **[D]**.
- **Språk:** primært engelsk; ni «additional languages» for eksperimentering (tysk, fransk, italiensk, japansk, koreansk, **nederlandsk**, polsk, portugisisk, spansk) — **ikke norsk** **[D]**. Kortet sier samtidig: «The model is currently intended for English speech only; other languages may produce unpredictable results.»
- **Diskvalifiserende for et produkt:** modellen **baker inn en hørbar AI-disclaimer** i hver generert fil og **vannmerker** lyden **[D]**. For en familieassistent som skal snakke naturlig er det en dealbreaker.
- **`VibeVoice-ASR` (7B)** — MIT, 50+ språk, diarisering, timestamps, streaming-checkpoint **[D]** (via tredjepartskilder; jeg fikk ikke sjekket model card direkte). Norsk er ikke bekreftet. Ikke relevant som S2S.

### 7.7 Step-Audio 2, GLM-4-Voice, MiniCPM-o, Baichuan-Omni, Ichigo, Llama-Omni, Freeze-Omni

Disse er samlet fordi konklusjonen er den samme for alle: **kinesisk/engelsk, Nivå B, CUDA, ingen norsk.**

| Modell | Fakta som betyr noe |
|---|---|
| **Step-Audio-2-mini** | Apache-2.0 **[D]**. Ende-til-ende, verktøykall og RAG er *dokumentert* — det er dens fremste egenskap for en assistent **[D]**. Språk: en, zh, kantonesisk, ja, ar **[D]**. URO-Bench nær GPT-4o Audio på kinesisk (77,81 vs 78,59) **[M]**. CUDA-only (`torch>=2.3-cu121`). |
| **GLM-4-Voice-9B** | ZH/EN **[D]**. 9B, token-basert streaming. Lite aktivitet; Kyutai lagde en «voice-of-reason»-variant i aug. 2026 (`kyutai/glm-4-voice-of-reason-9b`), noe som tyder på at originalen er moden men ikke videreutviklet. |
| **MiniCPM-o 2.6** | Apache-2.0 **[D]**. **int4 = 7,6 GB** → passer 12 GB **[D]**. «Bilingual real-time speech conversation … English and Chinese» **[D]**. TDM-mekanisme for strømming, kan lytte og snakke samtidig **[D]** → nærmest Nivå A av de små. VoiceBench 71,2 **[D]**. Har også `MiniCPM-o-2_6-gguf` i 16 størrelser → CPU/llama.cpp. **Beste «lille» omni-modell, men uten norsk.** |
| **Baichuan-Omni-1.5** | ZH/EN «bilingual real-time conversations» **[D]**. Ikke full-duplex. |
| **Ichigo** | Engelsk, destillerer Whisper inn i Llama. Ikke full-duplex, ikke norsk. |
| **Llama-Omni** | 8B, ~226 ms latens **[M]**, engelsk, Nivå B. Forlatt av utviklerne. |
| **Freeze-Omni** | 7B, VAD-styrt chunk-vis prosessering, en/zh, VoiceBench 55,2 **[D]**. Interessant som *metode* (VAD-basert duplex uten å trene duplex), men svak kvalitet. |

### 7.8 Hertz-dev

`si-pbc/hertz-dev` — 8,5B, **Apache-2.0** **[D]**, «first base model for full-duplex conversational audio», trent på 20 millioner timer lyd **[D]**. **Engelsk.** Nivå A, men som *base-modell* uten instruksjonsfølging. 8,5B bf16 ~17 GB → passer ikke uten kvantisering. Lite aktivitet etter 2025. **Forkastes** — Moshi gjør samme nytten bedre og er bedre vedlikeholdt.

### 7.9 De nye 2026-modellene som faktisk betyr noe for 12 GB

Dette er de viktigste funnene i kartleggingen, og de var ikke i oppgavens kandidatliste.

**`nvidia/personaplex-7b-v1`** — 15.01.2026
- Full-duplex S2S bygget på **Moshi-arkitektur og -vekter**, med personlighets- og stemmestyring via tekstprompt + lydreferanse **[D]**.
- **Engelsk-only** **[D]** (bekreftet av flere uavhengige kilder; repoet er gated så jeg fikk ikke lest kortet selv).
- **~112 ms per step** **[M]**. ONNX-int8: **12,1 GB VRAM, RTF 1,12×** (altså litt tregere enn sanntid); 8-bit ~9,5 GB **[M]** (soniqo/PersonaPlex-7B-ONNX).
- Lisens: NVIDIA Open Model License **[A]** — må verifiseres, repoet er gated.
- **Interessant fordi:** ONNX-eksport finnes, og ONNX Runtime kan kjøre på DirectML/OpenVINO → *potensiell* ikke-CUDA-sti **[A]**. Men engelsk.

**`nvidia/NVIDIA-NemotronLabs-VoiceChat-11B`** — 29.07.2026
- Åpen full-duplex S2S, **~450 ms tur-taking**, live verktøykall **[M]**. Basert på Nemotron-Nano-9B-v2.
- Lisens **openmdw-1.1**, **engelsk** **[D]**. 11B → bf16 ~22 GB; det finnes GGUF (`hoidhxd/…-GGUF`, q4/q8) og MLX 4-bit/8-bit **[D]**, så 4-bit ~7 GB **[A]** kan passe i 12 GB.
- Pipecat har en egen «Spark»-variant (`pipecat-ai/NVIDIA-NemotronLabs-VoiceChat-11B-Spark`) → **rammeverksstøtte finnes** **[D]**.
- **Engelsk. Ikke norsk.**

**`higurashi-ai/Haru-4B`** — 12.11.2026 (dette er den viktigste enkeltmodellen i rapporten)
- **Native full-duplex ved 7,5 Hz / 133 ms.** Hver frame: brukerlyd inn, egen lyd + tekst ut. Brukerlyd, modelllyd og modelltekst legges sammen i *samme* posisjon i språkmodellen, så lytting og tale aldri venter på hverandre **[D]**.
- **4B** (Qwen3.5-4B, 32 lag, hidden 2560), **VibeVoice**-codec (24 kHz), 4-lags MLP-hode med MeanFlow — **én samplingssteg**, ingen diskrete lydtokens, ingen separat audio-transformer **[D]**.
- **Apache-2.0** **[D]**. **~12 GB** offisielt for NVIDIA **[D]**; GGUF: F16 10,56 GB, **Q8 6,62 GB**, Q6 5,61, Q5 5,05, Q4 4,52 **[D]**.
- **Backend: bredest i klassen.** PyTorch, MLX (med native macOS-app), `speech.cpp` (CPU/Metal/**Vulkan**), vLLM-Omni-plugin, GPTQ-W4A16 for vLLM-Omni, og en «cmf»-variant merket cuda/vulkan/metal **[D]**.
- **Målte hastigheter [M]:** RTX 2080 + Vulkan, Q8: 34 ms/step (p50), RTFx 3,94. Q4: 26 ms, RTFx 5,07. Apple M5 Metal Q8: 60 ms. **Alt under 133 ms er sanntid.**
- **Begrensninger [D]:** 9 språk — en, es, pt, de, fr, zh, ja, ru, ko — **ingen norsk, ingen skandinavisk**. Og: «pretrained base model, released for research … not a reliable source of facts, does not follow instructions as an assistant does, and breaks easily.»
- **Hvorfor det er viktig:** Det beviser at **ekte full-duplex i 4B-klassen er løst teknisk i 2026**, at det går i 12 GB, og at det kjører på Vulkan. Det som mangler er (a) norsk og (b) assistent-oppførsel. Begge er trenbare — men det er et treningsprosjekt.

---

## 8. Per-rammeverk-notater

### 8.1 Pipecat — anbefalt orkestrator

https://github.com/pipecat-ai/pipecat · https://docs.pipecat.ai

**Hva det er [D]:** Python-rammeverk for sanntids tale- og multimodale agenter. Pipeline av komponenter (transport → VAD → STT → LLM → TTS → transport), med `InterruptionFrame` som propaganderes nedstrøms og kutter køen.

**Styrker for Nimay [D]:**
- **Avbrytelse er førsteklasses:** `InterruptionFrame` + VAD-analyse gjør barge-in til få linjer kode.
- **AEC/rene signaler:** egne integrasjoner for **Krisp Viva**, **Koala**, **ai-coustics** og **RNNoise**, pluss **Silero VAD**.
- **Transport:** Daily (WebRTC), LiveKit (WebRTC), SmallWebRTC, FastAPI-websocket, websocket-server, WhatsApp. WebRTC-transportene gir ekte AEC i klienten.
- **Lokale komponenter:** Whisper-STT, Kokoro/Piper/XTTS-TTS → alt kan kjøres lokalt.
- **Modenhet:** stort økosystem, CLI, sky, offisielle klient-SDK-er for JS/React/React Native/Swift/Kotlin/C++/ESP32. Egne debug-verktøy (Whisker, Tail).
- **Relevant mønster:** `LLMWithBackend` — «pairs a fast voice model with a slower backend model that runs the tools, and the voice keeps talking while the backend works». **Dette er presis arkitekturen Nimay trenger** for en hybrid assistent.

**Begrensning [D]:**
- **S2S-integrasjonene er alle skybaserte:** AWS Nova Sonic, Azure Voice Live, Gemini Live, Grok, OpenAI Realtime, Rime Prism, Ultravox, Zoom. **Ingen lokal S2S-modell** (Moshi/Haru/Sophon) i den offisielle listen. Lokal S2S må skrives som egen `FrameProcessor` **[A]**.
- Ingen egen AEC — den kommer fra transporten eller en filterintegrasjon.

### 8.2 LiveKit Agents — det mest modne, men tyngre

https://docs.livekit.io/agents/

**Styrker [D]:**
- **Adaptive interruption handling** — modellen analyserer akustikken for å avgjøre om brukeren faktisk avbryter. Egen dokumentasjonsside, egne metrics, cooldown for tur-grenser.
- **Tur-detektor** (egen modell) + **Silero VAD-plugin** + «turn-taking tuning».
- **AEC i klienten** (WebRTC), Krisp støyisolering, voice isolation.
- Produksjonsmoden: agent-server, dispatch, job-livssyklus, telemetri.

**Begrensning:** drar inn LiveKit-serveren som infrastruktur. For en *lokal familieassistent* på én maskin er det mer enn nødvendig **[A]**. Men hvis Nimay skal nås fra flere rom/telefoner, er det den riktige.

### 8.3 moshi-server — bare hvis vi velger Moshi-linjen

Rust-server (`cargo install --features cuda moshi-server`), websocket, batching (batch 64 på L40S gir 3× sanntid for STT) **[D]**. Brukes i produksjon av Kyutai for Unmute. **CUDA eller Metal** — ingen XPU **[D]**. Barge-in er iboende i modellen. Ikke egnet som generell orkestrator (ingen LLM-verktøy, ingen TTS-valg).

### 8.4 Speaches — nyttig som STT/TTS-backend

OpenAI-kompatibel server for tale-til-tekst, oversettelse og tale **[D]**. **Streaming via SSE** når lyd transkriberes, og en **Realtime-API over WebSocket** **[D]**. Motorer: faster-whisper for STT, piper/Kokoro for TTS **[D]**. Ikke en orkestrator (ingen barge-in-logikk), men et ryddig grensesnitt hvis Nimay vil ha én «tale-API» internt. **NB-Whisper kan kjøres via faster-whisper hvis den konverteres til CTranslate2** **[A]** — det er en reell integrasjonsvei.

### 8.5 WhisperLive

Websocket-streaming av Whisper. Enkelt og fungerer, men ingen tur-taking, ingen AEC, ingen TTS. **Bare relevant hvis man vil ha live transkripsjon** (f.eks. undertekster i Nimay), ikke som samtalemotor **[A]**.

### 8.6 Silero VAD

MIT, ~2 MB, ONNX. **~220–240 µs per chunk på CPU** (median, enkelttråd) **[M]**, og nyere v6.2-målinger viser 0,059–0,262 ms avhengig av chunk-størrelse **[M]**. Dette er ikke en modell man vurderer — det er en modell man bruker. **Anbefales ubetinget**, også i en kaskade, både for tur-slutt og for å dempe STT-kostnad.

### 8.7 TEN framework

Agora-drevet, åpen kilde. **TEN VAD** (lettvekts strømmende VAD) og **TEN Turn Detection** for full-duplex dialog **[D]**. RTC-laget er Agoras. **Ikke anbefalt for Nimay:** skyavhengigheten strider mot «lokal»-premisset, og fellesskapet er mindre enn Pipecats.

### 8.8 RealtimeVoiceChat — les, ikke bruk

`KoljaB/RealtimeVoiceChat`: websocket + faster-whisper + Kokoro/Orpheus/Coqui, egen tur-deteksjon **[D]**. Grei som **referanseimplementasjon** for hvordan man får en kaskade til å føles flytende på én maskin. Ikke et rammeverk man bygger et produkt på (enkeltvedlikeholdt prosjekt).

---

## 9. Norsk-spørsmålet: hvorfor ingen S2S-modell duger i dag

Dette er kjernen i rapporten, så det fortjener å bli sagt presist.

### 9.1 Hva som finnes dokumentert

| Kategori | Norsk støtte | Kilde |
|---|---|---|
| Åpne S2S-modeller (Moshi, Sophon, Qwen-Omni, Step-Audio, MiniCPM-o, PersonaPlex, VoiceChat, Haru) | **Ingen** | Språklistene i §7 |
| Norsk ASR | **Ja, utmerket** — NB-Whisper, Apache-2.0, 66 000 t | [model card](https://huggingface.co/NbAiLab/nb-whisper-large) |
| Norsk TTS | **Ja, nytt** — VoxCPM2 (30 språk inkl. no) + NB-AiLab fin-tune | [VoxCPM2](https://huggingface.co/openbmb/VoxCPM2), [NB Space](https://huggingface.co/spaces/NbAiLab/nb-tts-voxcpm2-voices-2607-demo) |
| Norsk S2S-treningsdata (dialog) | **Ukjent/nei** | ikke funnet |
| Norsk S2S-modell | **Finnes ikke** | – |

### 9.2 Hvorfor ikke bare fin-tune Moshi på norsk?

Fristende, men tre grunner til at det er et forskningsprosjekt og ikke en konfigurasjonsoppgave **[A, men godt begrunnet]**:

1. **Moshi er ikke en tekstmodell med lyd på toppen.** Den er trent ende-til-ende med to lydstrømmer. Å bytte språk krever at både «lytte»- og «snakke»-siden læres på nytt. Japanske `llm-jp/llm-jp-moshi-v1.1-base` er et helt prosjekt — ikke en LoRA.
2. **Man trenger norsk samtalelyd, ikke norsk leseopptak.** NB-Whisper er trent på 66 000 t, men det er *transkripsjonsdata* (Stortinget, NRK, lydbøker) — monolog, ikke dialog med overlapp, avbrytelser og back-channel. Nettopp overlapp er det Moshi er bygget for.
3. **Community-fin-tunes på andre språk er svake.** Tysk Moshi-LoRA, hebraisk Moshi, italiensk Moshi — alle er hobbyprosjekter uten publiserte kvalitetsmålinger. Det er ingen grunn til å tro at norsk går bedre.

**Unntaket:** Haru-4B er en *mye* bedre kandidat for fin-tuning enn Moshi, fordi (a) den er 4B, (b) den har en dokumentert GGUF/`speech.cpp`-sti, (c) den bruker en tekst-backbone (Qwen3.5-4B) som allerede kan norsk tekst, og (d) MeanFlow-hodet er lite og muligens kan fryses. Men også her mangler dialogdata.

### 9.3 Den ærlige konklusjonen

**Norsk full-duplex i dag = kaskade.** Alt annet er forskning. Det er ikke en svakhet ved Nimay — det er status i feltet. Selv Kyutai, som fant opp Moshi, bruker kaskade i produktet sitt (Unmute).

---

## 10. Ikke-CUDA: Intel Arc og CPU

Oppgaven spurte eksplisitt om Intel Arc (XPU/SYCL/Vulkan). Dette er et eget kapittel fordi det er der de fleste modellene faller.

### 10.1 Hva som *ikke* fungerer på Arc

| Teknologi | Hvorfor det blokkerer | Modeller som rammes |
|---|---|---|
| **vLLM / vLLM-Omni** | CUDA-kernels, flash-attn, FP8 | Sophon (alle), Qwen3-Omni |
| **flash-attn 2** | CUDA-only | Qwen2.5/3-Omni, Step-Audio |
| **moshi-server (`--features cuda`)** | Rust-crate med cuda-feature | Moshi, PersonaPlex, DSM |
| **`torch.cuda`-antagelser** | Mange repoer hardkoder `device="cuda"` | de fleste |

### 10.2 Hva som *fungerer*

| Sti | Status | Kilde |
|---|---|---|
| **llama.cpp / Vulkan** | Fungerer på Arc (A770/B580). Kjente ytelsesregresjoner i enkelte builds, delvis rettet. | [llama.cpp#18402](https://github.com/ggml-org/llama.cpp/issues/18402), [#28822](https://github.com/ggml-org/llama.cpp/pull/28822) |
| **`speech.cpp` / Vulkan** | **Haru-4B målt på RTX 2080 + Vulkan**: 34 ms/step Q8, 26 ms Q4 **[M]**. Samme backend finnes for Arc **[A]**. | [Haru-4B-GGUF](https://huggingface.co/sakasegawa/Haru-4B-GGUF) |
| **OpenVINO (Whisper)** | Moden sti for Intel-GPU/NPU. `whisper-local` har opt-in OpenVINO-backend med «5.4x»-påstand **[M]**. | [diskusjon](https://github.com/drajb/whisper-local/discussions/5), [Medium: Kokoro+Whisper på B50](https://medium.com/@mkhomutskyi/local-speech-intel-arc-kokoro-whisper-9bda0531ee17) |
| **PyTorch XPU** | Fungerer for enklere modeller (Kokoro TTS er demonstrert på Arc B50) **[M]**. | samme Medium-artikkel |
| **IPEX-LLM** | Offisiell Intel-sti for LLM på Arc (inkl. B580); 70+ verifiserte modeller inkl. **Whisper** **[D]** | [intel/ipex-llm](https://github.com/intel/ipex-llm) |
| **ONNX Runtime / DirectML** | PersonaPlex og moshiko har ONNX-eksporter → *teoretisk* Intel-sti **[A]** | [soniqo/PersonaPlex-7B-ONNX](https://huggingface.co/soniqo/PersonaPlex-7B-ONNX), [justinchuby/moshiko-…-onnx-catalogue](https://huggingface.co/justinchuby/moshiko-full-duplex-onnx-catalogue) |
| **SYCL (nextsycl)** | Sophon-Flash portert til SYCL; kjører på Intel-kort, men trenger 21,6–27,4 GiB **[M]** | [nextsycl](https://github.com/maxfridbe/nextsycl/blob/main/docs/ports/sophon-realtime.md) |

### 10.3 Konsekvens for Nimay

Hvis Nimay skal kjøre på **Intel Arc 12 GB**, er den realistiske stien:

```
mikrofon → WebRTC (AEC i klient) → Silero VAD (CPU)
   → NB-Whisper via OpenVINO eller whisper.cpp/Vulkan   [STT, norsk]
   → LLM via IPEX-LLM eller llama.cpp/Vulkan             [norsk-tekst-LLM, int4]
   → VoxCPM2 via PyTorch XPU (uverifisert)               [TTS, norsk]
   → høyttaler
```

**VoxCPM2 på XPU er den store usikkerheten [A].** Den er diffusjonsbasert med custom kernels; jeg finner ingen rapport om at den kjører på Arc. Fallback: Kokoro (ingen norsk) eller NB-AiLab-demoen via API — som bryter «lokalt».

Hvis Nimay i stedet kan bruke **NVIDIA 12 GB**, er bildet mye lysere: CUDA fungerer for alt, og Haru-4B/Moshi q8/PersonaPlex int8 er alle innenfor rekkevidde.

**Dette er en beslutning prosjektet må ta først:** Intel Arc eller NVIDIA? Halvparten av modellkatalogen avhenger av svaret.

---

## 11. Anbefaling

### 11.1 Test disse tre først — i denne rekkefølgen

#### Test 1 (høyest verdi): Norsk kaskade i Pipecat — «føles det som en samtale?»
**Mål:** bevise at norsk barge-in er gjennomførbart på 12 GB, og måle hvor ille forsinkelsen blir.

- **STT:** NB-Whisper `large-distil-turbo` (756M) eller `medium`, via faster-whisper/CTranslate2 eller whisper.cpp.
- **LLM:** en norskkapabel 4B i int4 (Qwen3-4B-klassen eller tilsvarende) — hold den *liten* for å ha VRAM igjen.
- **TTS:** VoxCPM2 int8 — og **sammenlign mot** `NbAiLab/nb-tts-voxcpm2-voices-2607` (samme base, norske stemmer).
- **Orkestrator:** Pipecat med `Silero VAD` + `InterruptionFrame` + WebRTC-transport (for AEC).
- **Mål:** tid til første lyd, tid til avbrytelse faktisk stopper lyden, andel falske avbrytelser (assistenten avbryter seg selv), og — viktigst — **tre familiemedlemmers subjektive dom**.

**Hvorfor først:** dette er den eneste konfigurasjonen som er *både* norsk *og* innenfor 12 GB. Alt annet er enten engelsk eller for stort. Hvis denne feiler på «samtalefølelse», vet vi at vi må ofre noe.

**Fallgruve å passe på:** ikke bruk stillhetsterskel alene som tur-slutt. Kopier Sophons idé: la LLM-en svare på «har brukeren snakket ferdig?» og bruk en terskel som faller med pauselengden **[D]**. Det er den enkeltendringen som mest sannsynlig gjør at det føles riktig.

#### Test 2 (nest høyest): Haru-4B som «referanseopplevelse» for ekte full-duplex
**Mål:** finne ut hvor mye Nivå A faktisk er verdt, før vi investerer i å bygge en troverdig simulering.

- Last Haru-4B **Q8 (6,6 GB)** via `speech.cpp` med Vulkan, eller PyTorch (~12 GB).
- Snakk engelsk med den i 10 minutter. Kjenn etter: merker man at den hører deg mens du snakker? Er avbrytelse umiddelbar?
- **Mål:** subjektiv «duplex-følelse» på en 1–5-skala, sammenlign med Test 1.

**Hvorfor:** hvis Haru føles fundamentalt bedre, er det verdt å vurdere å (a) akseptere engelsk for visse funksjoner, eller (b) starte et fin-tuningsspor. Hvis den *ikke* føles bedre, har vi spart et år med forskning. **Dette er den billigste måten å kjøpe informasjon.**

Bonus: dette er også den eneste testen som gir mening på Intel Arc, siden `speech.cpp` har Vulkan-backend.

#### Test 3 (betinget): Kan Haru-4B lære norsk?
**Mål:** avklare om et fin-tuningsspor er realistisk *før* noen lover det bort.

- Ikke full trening. En **diagnostisk probe**: ta Haru-4B, gi den norsk tekst i systemprompten, og se om den i det hele tatt *prøver* å snakke norsk eller bare babler **[A]**.
- Sjekk samtidig om Qwen3.5-4B-backbonen (som Haru bruker) kan norsk tekst — det er nesten sikkert ja, siden Qwen3-serien er flerspråklig. **Det er hjernen som kan norsk; det er lyd-delen som ikke kan.**
- Vurder datatilgang: finnes norsk *dialog*-lyd med tillatelse? Språkbanken har mye, men ikke samtale med overlapp.

**Hvorfor betinget:** dette er forskning. Det bør bare startes hvis Test 1 viser at kaskaden ikke er god nok *og* Test 2 viser at Nivå A er vesentlig bedre.

### 11.2 Forkast disse — og hvorfor

| Forkast | Grunn |
|---|---|
| **«Moshi 2»** | **Finnes ikke.** SEO-innhold påstår det; ingen primærkilde. Bruk ikke tid på det. |
| **Sophon-Realtime 32B (alle bygg)** | 55 GB VRAM **[D]**. Uaktuelt på 12 GB. zh/en. |
| **Sophon-Realtime 4B (alle bygg)** | **21 GB VRAM** **[D]** — fortsatt nesten dobbelt av budsjettet. zh/en. Den beste modellen vi ikke kan bruke. |
| **Qwen3-Omni-30B-A3B** | ≳33 GB selv i FP8; **ingen norsk i tale-listene** **[D]**. |
| **VibeVoice-Realtime-0.5B** | Ren TTS, ikke S2S. **Baker inn hørbar AI-disclaimer + vannmerke** **[D]**. Engelsk. Uforenlig med en naturlig familieassistent. |
| **Step-Audio-2-mini** | En/zh/ja/ar. CUDA-only. Nivå B. Ingenting norsk. |
| **GLM-4-Voice-9B** | zh/en. Gammel (2024-12), lite vedlikeholdt. |
| **Baichuan-Omni-1.5, Ichigo, Llama-Omni, Freeze-Omni** | zh/en eller en. Nivå B. Svakere enn alternativene på alle akser. Freeze-Omni VoiceBench 55,2 vs Moshi 29,5 vs MiniCPM-o 71,2 — alle tre under Sophon 4B 62,4. |
| **Hertz-dev** | 8,5B, engelsk, base-modell, lite vedlikeholdt. Moshi er bedre på samme nisje. |
| **Unmute som rammeverk** | Referansearkitektur, ikke et rammeverk å adoptere. Krever 3 GPU-er i dokumentert oppsett **[D]**. **Les den, ikke bruk den.** |
| **TEN framework** | Agora-skyavhengighet strider mot «lokalt». |
| **RealtimeVoiceChat som rammeverk** | Enkeltprosjekt. Nyttig som lesestoff. |
| **Kyutai STT/TTS/DSM-modeller** | en/fr. Gode — men ikke norske. **Unntak: lær *metoden* (delay, semantisk VAD).** |
| **PersonaPlex / VoiceChat 11B for norsk** | Begge engelsk-only **[D]**. PersonaPlex er verdt å nevne fordi den passer i 12 GB int8, men den er ikke norsk. |

### 11.3 Hva jeg *ikke* ville forkastet, men utsatt

- **MiniCPM-o 2.6 int4 (7,6 GB):** den eneste små omni-modellen som passer, med TDM full-duplex-lignende oppførsel. Verdt et eksperiment hvis man vil se hvor god en *liten* ende-til-ende-modell er — men den er en+zh.
- **Qwen2.5-Omni-7B int4:** samme logikk. Hvis Nimay noen gang skal svare på engelsk (f.eks. for gjester), er dette en kandidat.
- **Speaches** som internt tale-API: ryddig, men Pipecat dekker behovet.

---

## 12. Hva vi ikke vet

Dette er listen jeg ville krevd at noen svarte på før budsjett ble satt. Sortert etter hvor mye det koster å ta feil.

1. **Hvor god er VoxCPM2 på norsk, egentlig?** Det finnes en demo (NB-AiLab-spacen) men **ingen publisert WER/MOS for norsk**, og ingen sammenligning mot NB-AiLabs egen TTS-baseline. [A] Vi vet at språket er *listet*; vi vet ikke om det er *bra*. **Dette er den største enkeltusikkerheten i hele anbefalingen.**
2. **Er `NbAiLab/nb-tts-voxcpm2-voices-2607` lovlig å bruke kommersielt?** Repoet er gated (401). Lisens, vektvilkår og om stemmene har samtykke er **uverifisert**. Må avklares.
3. **Hvor fort er NB-Whisper i praksis, strømmende?** Den er ikke trent for strømming (30 s vinduer, Whisper-arkitektur). `large-distil-turbo` er 756M, men jeg finner ingen måling av *tid til delvis transkript*. [A] Kan bli 300–800 ms — som er for mye for en god kaskade.
4. **Fungerer VoxCPM2 på Intel Arc?** Ingen rapport funnet. Diffusjonsbasert TTS med custom kernels. [A] Sannsynligvis ikke uten arbeid.
5. **Hva er PersonaPlex' lisensvilkår?** Repoet er gated; jeg fikk 401. «NVIDIA Open Model License» er antatt fra tredjepartskilde. [A]
6. **Er 12 GB en NVIDIA-maskin eller Intel Arc?** Rapporten dekker begge, men anbefalingen blir *vesentlig* forskjellig. Dette må avklares før Test 1 dimensjoneres.
7. **Hvor mye dialoglyd på norsk finnes med kommersielle rettigheter?** For et fin-tuningsspor er dette den avgjørende ressursen, og jeg har ikke kartlagt den. Språkbanken/NB har mye *monolog*; dialog med overlapp er noe annet.
8. **Tåler familien latens på 1,5–2,5 s?** All forskning på samtalefølelse sier at over ~1 s føles det som en maskin. Kaskaden vil ligge der. [A] Dette er en produktbeslutning, ikke en teknisk.
9. **Hvordan oppfører AEC seg med høyttaler + mikrofon i samme rom på familiehardware?** Uten headset er dette den vanligste feilmodusen. [A] Må testes fysisk, ikke leses.
10. **Er «Moshi 2»-ryktene en forvarsel om noe som kommer?** Kyutai har ikke annonsert det. Men feltet beveger seg raskt — Haru-4B kom 12.11.2026, Sophon 13.11.2026. **Rapporten bør revideres om 3–6 måneder.** [A]
11. **MiniCPM-o 4.5** dukket opp i en kilde men jeg fikk ikke verifisert den. [A] Kan være relevant hvis den har flere talespråk.
12. **Hva er den faktiske kvaliteten på Haru-4B på de 9 språkene?** Utvikleren publiserer ingen WER/MOS per språk — bare arkitektur og hastighet. [A] «9 språk» kan bety alt fra flytende til knapt brukbart.

---

## 13. Kilder

**Primærkilder (model cards og repoer, lest 28.11.2026):**
- https://huggingface.co/kyutai/moshiko-pytorch-bf16
- https://huggingface.co/kyutai/moshiko-candle-q8 · https://huggingface.co/kyutai/moshika-pytorch-bf16
- https://huggingface.co/kyutai/moshika-rag-pytorch-bf16 · https://huggingface.co/kyutai/moshika-rl-seamless
- https://huggingface.co/kyutai/mimi · https://huggingface.co/kyutai/pocket-tts · https://huggingface.co/kyutai/hibiki-zero-3b-pytorch-bf16
- https://github.com/kyutai-labs/moshi · https://github.com/kyutai-labs/delayed-streams-modeling · https://github.com/kyutai-labs/unmute
- https://kyutai.org/blog · https://kyutai.org/blog/2026-06-10-interactivity/ · https://kyutai.org/blog/2026-04-30-moshi-rag/
- https://huggingface.co/adventists-ai/Sophon-Realtime-32B-Flash · https://huggingface.co/adventists-ai/Sophon-Realtime-4B-Flash
- https://github.com/adventists-ai/sophon-realtime
- https://github.com/maxfridbe/nextsycl/blob/main/docs/ports/sophon-realtime.md (uavhengig SYCL-port og målinger)
- https://huggingface.co/Qwen/Qwen3-Omni-30B-A3B-Instruct · https://huggingface.co/Qwen/Qwen2.5-Omni-7B
- https://huggingface.co/microsoft/VibeVoice-Realtime-0.5B
- https://huggingface.co/stepfun-ai/Step-Audio-2-mini · https://arxiv.org/abs/2507.16632
- https://huggingface.co/openbmb/MiniCPM-o-2_6 · https://huggingface.co/openbmb/MiniCPM-o-2_6-int4
- https://github.com/Standard-Intelligence/hertz-dev · https://huggingface.co/si-pbc/hertz-dev
- https://huggingface.co/higurashi-ai/Haru-4B · https://huggingface.co/sakasegawa/Haru-4B-GGUF · https://github.com/higurashi-ai/Haru
- https://huggingface.co/nvidia/NVIDIA-NemotronLabs-VoiceChat-11B (metadata; kort ikke lest i sin helhet)
- https://huggingface.co/openbmb/VoxCPM2 · https://huggingface.co/spaces/NbAiLab/nb-tts-voxcpm2-voices-2607-demo
- https://huggingface.co/NbAiLab/nb-whisper-large · https://github.com/NbAiLab/nb-whisper
- https://github.com/pipecat-ai/pipecat · https://docs.pipecat.ai
- https://docs.livekit.io/agents/logic/turns/adaptive-interruption-handling/
- https://github.com/livekit/agents · https://github.com/livekit/agents/issues/6033
- https://github.com/snakers4/silero-vad · https://github.com/koljab/realtimevoicechat
- https://github.com/speaches-ai/speaches · https://github.com/intel/ipex-llm

**Sekundærkilder (brukt med forsiktighet):**
- https://huggingface.co/soniqo/PersonaPlex-7B-ONNX (int8-VRAM og RTF; PersonaPlex-kortet selv er gated)
- https://www.opensourceforu.com/2026/08/nvidia-open-sources-personaplex-built-on-moshi/ (engelsk-only)
- https://lifeboat.com/blog/2026/01/nvidia-releases-personaplex-7b-v1-… (utgivelsesdato)
- https://llmconfigurator.com/pl/blog/local-voice-models-2026 (oversikt, ikke verifisert)
- https://medium.com/@mkhomutskyi/local-speech-intel-arc-kokoro-whisper-9bda0531ee17 (Intel Arc B50, Kokoro + OpenVINO Whisper)
- https://github.com/ggml-org/llama.cpp/issues/18402 · /pull/28822 (Vulkan-ytelse på Arc)

**Kilder jeg aktivt avviser:**
- https://webturing.com.tr/haber/kyutai-moshi-2-… og https://ailaunchwatch.com/ai-tools/kyutai-moshi-2-voice — påstår «Moshi 2.0» med 100 ms latens. Ingen primærkilde, ingen repo, ingen vekter. **Ikke brukt som faktagrunnlag.**

---

## 14. Neste steg (forslag, ikke bestilling)

1. **Avklar maskinvaren** (NVIDIA vs Intel Arc) — dette endrer halve katalogen.
2. **Lytt på NB-VoxCPM2-demoen** og gjør en subjektiv vurdering før noe kodes. Det koster 10 minutter og avklarer den største usikkerheten.
3. **Kjør Test 1 som en 1-dags spike**, ikke som et prosjekt. Målet er ett tall: tid fra bruker slutter å snakke til første lyd.
4. **Kjør Test 2 parallelt** hvis maskinvaren tillater det — den gir svaret på om Nivå A er verdt jakten.
5. **Revisiter denne rapporten om 3–6 måneder.** Feltet beveget seg mer i november 2026 enn i hele 2025.
