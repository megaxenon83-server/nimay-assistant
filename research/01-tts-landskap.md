# 01 — Landskapet for lokal, åpen norsk TTS

**Prosjekt:** Nimay — lokal, norsk, familiebasert AI-assistent
**Dato for kartlegging:** 28. november 2026
**Omfang:** lokale, åpne tekst-til-tale-modeller som realistisk kan gi naturlig, uttrykksfull **norsk** tale med latter, følelser og streaming — på Intel Arc B580 12 GB, NVIDIA RTX 4080 16 GB, og på sikt Android.
**Metode:** primærkilder bare — model cards via `huggingface.co/<repo>/raw/main/README.md`, HF-API-metadata, lisensfiler, offisiell dokumentasjon, leverandørblogger. Ingenting er installert, ingenting er lastet ned, ingen eksisterende installasjon er endret.

**Konvensjon:** `UBEKREFTET` = jeg har ikke kunnet verifisere påstanden i en primærkilde. `(est.)` = utregnet anslag fra parameterantall, ikke oppgitt av utgiver.

---

## 1. Kort oppsummering

1. **Norsk er ikke lenger en mangelvare, men det er fortsatt en andrerangsborger.** Seks modeller fører `no` eksplisitt i model card-metadata: VoxCPM2, Fish S2 Pro, Fish Drama 3, Chatterbox Multilingual V3, Higgs TTS 3 og ZONOS3-Mini. De fire store "hype"-modellene Qwen3-TTS, Fun-CosyVoice3, IndexTTS-2.5 og VibeVoice støtter **ikke** norsk i det hele tatt.

2. **Bare to modeller kombinerer norsk + ekte åpen kommersiell lisens + streaming: VoxCPM2 (Apache-2.0) og ZONOS3-Mini (Apache-2.0).** Dette er de to eneste som uten videre kan brukes i et kommersielt Nimay-produkt.

3. **Chatterbox Multilingual V3 har den sterkeste *dokumenterte* norske kvalitetsmålingen** — Resemble AI oppgir norsk i CER-båndet 1–5 %, som de selv kaller "production-ready for general use" — men selskapet **la ned TTS-satsingen i august 2026**. Repoet er arkiv, ikke vedlikeholdt.

4. **Higgs TTS 3 har den mest aggressive norske påstanden** (norsk i "WER/CER under 5 — polished, production-quality"-tieren av 85 språk) **og den beste uttrykkskontrollen** (21 emosjonstokens, 9 lydeffekter inkl. `[sfx:laughter]`), men lisensen er **research/non-commercial**. Kun referanse, ikke produksjon.

5. **Intel Arc B580 er farbar, men andrerangs.** Vulkan-veien via ggml er den eneste som er *direkte dokumentert* for disse modellene (VoxCPM2-GGUF, ZONOS3-Mini C++/ggml-server). PyTorch XPU/IPEX fungerer for alle PyTorch-baserte motorer, men yter "mellom CPU og CUDA — ~2–3× over CPU". Ingen av modellene krever flash-attention (Qwen3-TTS *anbefaler* det; det er CUDA-only og dermed en felle på Arc).

6. **Streaming er blitt standard, ikke unntak.** VoxCPM2 (`generate_streaming()`), Qwen3-TTS (97 ms), CosyVoice3 (150 ms), Fish S2 Pro (~100 ms TTFA), Higgs TTS 3 (SSE), ZONOS3-Mini (80 ms median TTFA) og Kyutai har alle reell inkrementell lyd. Chatterbox har *ikke* en dokumentert streaming-API — bare en TTFB-måling.

7. **Latter er et løst problem i 2026 — men bare hos de kommersielt utilgjengelige.** Fish S2 Pro (15 000+ fritekst-tags inkl. `[laughing]`, `[chuckle]`, `[sigh]`) og Higgs TTS 3 (`[sfx:laughter]`) er best. VoxCPM2 og ZONOS3-Mini styrer følelser via naturlig språk / akustiske kontroller, ikke diskrete latter-tokens.

8. **Android-veien går gjennom ggml/WebGPU, ikke PyTorch.** ZONOS3-Mini har CPU/CUDA/Metal/**Vulkan**-server + WebGPU-build og 100M aktive parametere — det eneste reelle Android-sporet i denne kartleggingen. Chatterbox Nano (110M, 3× realtid på 8 CPU-kjerner) er arkitektonisk interessant, men engelsk-only.

9. **Dagens Piper-løsning er verifisert og holder stand som fallback.** `no/no_NO/talesyntese/medium/no_NO-talesyntese-medium.onnx` finnes, er 63 221 984 byte (~63 MB), MIT-lisens. Den er CPU-realtid, men har null emosjon, null cloning og null setningsintern streaming.

10. **Lisens er den hardeste flaskehalsen, ikke teknologien.** Av 17 undersøkte modeller er bare 5 trygt kommersielt brukbare *og* norskdyktige: VoxCPM2, ZONOS3-Mini, Chatterbox V3 (MIT, men død), Kokoro (ikke norsk) og Piper (ikke uttrykksfull).

### De 3–4 mest lovende kandidatene for norsk

| Rang | Kandidat | Hvorfor |
|---|---|---|
| **1** | **openbmb/VoxCPM2** | Eneste modell som er *både* Apache-2.0, eksplisitt norsk, 48 kHz, dokumentert streaming, ~8 GB VRAM, og som har en fungerende Vulkan/GGUF-vei for Arc B580. Best totalpakke. |
| **2** | **Zyphra/ZONOS3-Mini** | Apache-2.0, eksplisitt norsk, 100M aktive parametere, 44.1 kHz, dokumentert Vulkan + WebGPU + ggml-CLI. Eneste seriøse Android- og Arc-historien. Modenhetsrisiko: 19 dager gammel. |
| **3** | **ResembleAI/chatterbox (Multilingual V3)** | Eneste modell med *kvantifisert* norsk kvalitet fra utgiver (CER 1–5 %). MIT, 500M, exaggeration-kontroll. Risiko: utfaset august 2026, ingen streaming-API. |
| **4** | **bosonai/higgs-tts-3-4b** (kun referanse) | Sterkeste norske WER-påstand + beste emosjon/latter-kontroll. Blokkert av non-commercial-lisens. Bruk som kvalitetsreferanse og Benchmark-motstander, ikke i produkt. |

---

## 2. Sammenligningstabell

Alle tall er fra model cards / HF-API med mindre annet er merket.

| Modell (HF-repo) | Utgitt | Størrelse | Lisens | Norsk? | Uttrykksfullhet | Streaming | Backends | VRAM (realistisk) | Intel Arc / Vulkan | Modenhet |
|---|---|---|---|---|---|---|---|---|---|---|
| **openbmb/VoxCPM2** | repo 2026-04-03, sist endret 2026-11-09 | 2,29 mrd (BF16), ~9,5 GB repo | **Apache-2.0** ✅ | ✅ `no` + "Norwegian" i språkliste | Voice design (naturlig språk: kjønn/alder/tone/emosjon/tempo), "controllable cloning" med stil, kontekststyrt prosodi. **Ingen** diskrete latter-tokens | ✅ `generate_streaming()`, RTF ~0,30 på 4090 | PyTorch CUDA ≥12.0, Nano-VLLM; **GGUF** via llama.cpp-omni (CPU/Metal/CUDA/**Vulkan**) og CrispASR (**Vulkan**) | **~8 GB** (oppgitt av utgiver) | ✅ Dokumentert (`-DGGML_VULKAN=ON`); CrispASR tester Intel B390 | 🟢 Moden, 974k nedlastinger, aktiv |
| **fishaudio/s2-pro** | 2026-03-09 | 4,56 mrd (BF16), 11 GB | ⚠️ **Fish Audio Research License — kun ikke-kommersielt** (gated checkbox) | ✅ `no` + `nn` | 🥇 **15 000+ fritekst-tags**: `[laughing]`, `[chuckle]`, `[sigh]`, `[angry]`, `[whisper]`, `[singing]`, `[screaming]`, `[panting]` m.fl. | ✅ SGLang, TTFA ~100 ms, RTF 0,195 (H200) | SGLang (CUDA), fish-speech; FP8-fellesskap | ~9,1 GB bf16 (est.), ~4,6 GB int8 (est.) | ⚠️ UBEKREFTET — SGLang er CUDA-sentrisk | 🟡 Aktiv, men lisens diskvalifiserer |
| **fishaudio/drama-3** | ~2026-10 (arXiv 2610.18010) | **35 mrd MoE, 3 mrd aktive**, FP8-eksperter | ⚠️ Fish Audio Community License (UBEKREFTET vilkår) | ✅ `no` + `nn` | Tags (`[sighs]`, `[laughs]`), multi-høyttaler (16 roller), "editing as continuation" | ✅ SGLang-Omni / vLLM-Omni, TTFA p50 88,9 ms | SGLang-Omni, vLLM-Omni | **~35 GB+ FP8** — passer ikke 12/16 GB | ❌ Urealistisk | 🟡 Helt ny, for stor for oss |
| **ResembleAI/chatterbox** (Multilingual V3) | 2025-04-24 (V2); V3-blog 2026-06-10 | 500M, ~2–3 GB repo | **MIT** ✅ | ✅ `no` + "Norwegian"; **CER 1–5 %** per utgiver | `exaggeration` (0–1+), `cfg_weight`, cloning fra referanseklipp. **Ingen** paralingvistiske tags i Multilingual | ❌ Ingen streaming-API dokumentert; blog oppgir TTFB <300 ms, RTF ~5 (H100, uoptimalisert) | PyTorch CUDA/MPS/CPU; `chatterbox-tts` pip; ONNX finnes for *Turbo* (engelsk) | ~2–3 GB bf16 (est.) | ✅ Dokumentert via PyTorch XPU/IPEX i Voicebox (Arc A- og B-serien) | 🔴 **Utfaset aug. 2026 — arkiv, ingen support** |
| **microsoft/VibeVoice-1.5B** | 2025-08 (arXiv 2508.19205) | 1,5 mrd | MIT + restriksjoner | ❌ **en + zh only**, andre språk "unsupported" | 4 høyttalere, 90 min, next-token diffusion | ⚠️ Ikke dokumentert for denne | PyTorch/transformers | ~3–4 GB | ⚠️ UBEKREFTET | 🟡 |
| **microsoft/VibeVoice-Realtime-0.5B** | 2025-08 | 0,5 mrd | MIT + restriksjoner | ❌ `en` only; 9 tilleggsspråk (de/fr/it/ja/ko/nl/pl/pt/es) — **ikke norsk** | Enkelthøyttaler, streaming tekstinput | ✅ ~300 ms første lyd | PyTorch/transformers, websocket-demo | ~1,5 GB (est.) | ⚠️ UBEKREFTET | 🟡 |
| **Qwen/Qwen3-TTS-12Hz-*** (1.7B/0.6B × CustomVoice/VoiceDesign/Base) | 2026-01 (arXiv 2601.15621) | 1,7 mrd / 0,6 mrd | **Apache-2.0** ✅ | ❌ **10 språk: zh,en,ja,ko,de,fr,ru,pt,es,it — ikke norsk** | Instruksstyrt emosjon/tone/tempo; VoiceDesign fra beskrivelse; 3-sek cloning | ✅ **97 ms**, Dual-Track hybrid | `qwen-tts` pip, vLLM-Omni; **anbefaler FlashAttention 2 (CUDA-only)** | ~3,4 GB bf16 (1.7B, est.) | ⚠️ FA2 er CUDA-only → må kjøres uten | 🟢 Moden, aktiv |
| **FunAudioLLM/Fun-CosyVoice3-0.5B-2512** | 2025-12 | 0,5 mrd | **Apache-2.0** ✅ | ❌ **9 språk — ikke norsk** (18+ kinesiske dialekter i stedet) | Instruct (emosjon/tempo/volum), `[breath]`, pronunciation inpainting | ✅ Bi-streaming, **150 ms** | PyTorch, vLLM, TensorRT-LLM (Triton); conda/py3.10, Linux-wheels | ~1,5 GB bf16 (est.) | ❌ UBEKREFTET; Linux-bundne wheels | 🟡 Aktiv |
| **bosonai/higgs-tts-3-4b** | 2026 | ~4 mrd (36 lag, 8 192 ctx) | ❌ **Boson Higgs TTS 3 Research and Non-Commercial License** | ✅✅ `no` i **"WER/CER < 5 — polished, production-quality"** (85 språk) | 🥇 **21 emosjonstokens**, 3 stil, **9 `[sfx:*]` inkl. `[sfx:laughter]`**, 10 prosoditokens — beste taggkontrollen | ✅ SSE, sub-sekund TTFA | SGLang-Omni, vLLM-Omni | ~8 GB bf16 (est.) | ⚠️ SGLang/vLLM = CUDA | 🟡 Ny, aktiv |
| **bosonai/higgs-tts-2-3b-base** | 2025 | 3,6 mrd LLM + 2,2 mrd DualFFN | ❌ Non-commercial ("other") | ❌ `en, zh, de, ko` only | Sterk på emosjon (EmergentTTS 75,7 % vinn), humming, musikk+språk | ⚠️ Ikke dokumentert | transformers ≥5.3, higgs-audio | ~11 GB bf16 (est.) | ⚠️ UBEKREFTET | 🟡 |
| **Zyphra/ZONOS3-Mini** | **2026-11-09** (sist endret 11-17) | 800M totalt / **~100M aktive** (MoE 64 eksperter, top-2) | **Apache-2.0** ✅ | ✅ `no` + "Norwegian" under Nord-Europa; egen `zonos3_mini_heads_no.json` | Voice cloning (60 s referanse eller 192-d embedding), 27 standardstemmer, kontroller: loudness/båndbredde/**taletempo**. Blogg hevder emosjonsstyring per ord → **UBEKREFTET** | ✅ Kausal multi-res iSTFT gjengir frame for frame; **80 ms median TTFA** @8 samtidige (H100) | PyTorch (CUDA-server), **MLX**, **C++/ggml server + CLI (CPU, CUDA, Metal, Vulkan)**, **WebGPU i nettleser**, `transformers`-port | ~1,6 GB bf16 (est.); **GGUF 663 MB** | ✅✅ **Vulkan dokumentert** i offisiell C++/ggml-runtime | 🟠 **Kun 19 dager gammel** — høy risiko, høy oppside |
| **sesame/csm-1b** | 2025-03 | 1 mrd | UBEKREFTET (gated) | **UBEKREFTET** (gated, HTTP 401) | UBEKREFTET | UBEKREFTET | UBEKREFTET | UBEKREFTET | UBEKREFTET | — |
| **IndexTeam/IndexTTS-2.5** | 2026-01 (arXiv 2601.03888) | 0,8 mrd GPT + flow matching + BigVGAN | ⚠️ **bilibili Model Use License** | ❌ **zh,en,ja,es,ar — ikke norsk** | Emosjonsvektor med 8 flyttall (happy/angry/sad/afraid/disgusted/melancholic/surprised/calm), hastighetskontroll, Pinyin/CMU/Kana | ❌ Ikke dokumentert; segmentvis med stillhet mellom | PyTorch, **krever NVIDIA-GPU**, ~6 GB VRAM | **~6 GB** (oppgitt) | ❌ "Requires an NVIDIA GPU" | 🟡 |
| **hexgrad/Kokoro-82M** | v1.0 2025-01-27 | 82M | **Apache-2.0** ✅ | ❌ **9 språk: en-US, en-GB, ja, zh, es, fr, hi, it, pt-BR — ikke norsk** | Ingen emosjonskontroll, ingen cloning, `speed`-parameter | ❌ Genererer hele ytringer; ingen chunk-API | PyTorch, ONNX, CPU-realtid | ~0,2–0,4 GB | ⚠️ UBEKREFTET | 🟢 Veldig moden |
| **kyutai/tts-1.6b-en_fr** | 2025-09 (arXiv 2509.08753) | **1,8 mrd** (navnet lyver) | **CC-BY-4.0** ✅ | ❌ **en + fr only** | Stemmekondisjonering kun via ferdiglagde embeddings (**ingen** zero-shot cloning, bevisst); ingen CFG | ✅✅ **Native streaming** — starter før hele teksten er inne | PyTorch (moshi), Rust-server | ~3,6 GB bf16 (est.) | ⚠️ UBEKREFTET | 🟢 Moden |
| **kyutai/pocket-tts** | — | **UBEKREFTET** (gated, HTTP 401) | UBEKREFTET | UBEKREFTET | UBEKREFTET | UBEKREFTET | UBEKREFTET | UBEKREFTET | UBEKREFTET | — |
| **rhasspy/piper-voices** (referanse) | løpende | medium-modell **63 221 984 B (~63 MB)** | **MIT** ✅ | ✅ `no` — `no/no_NO/talesyntese/medium/` + `no/no_NO/nvcc/` | ❌ Ingen emosjon, ingen cloning, ingen stil | ❌ Setningsvis; ingen inkrementell chunking | ONNX Runtime, CPU-only | ~0,1–0,2 GB RAM | ⚠️ CPU-only i praksis | 🟢 Moden, men statisk |

---

## 3. Per-modell-notater med kilder

### 3.1 openbmb/VoxCPM2 — hovedkandidat

- **Repo/versjon:** `openbmb/VoxCPM2`, HF-API: opprettet 2026-04-03, `lastModified` 2026-11-09, `sha 7936080b`. 973 830 nedlastinger, 1 829 likes. Filer: `model.safetensors`, `audiovae.pth`, `config.json`.
- **Størrelse:** `safetensors.parameters.BF16 = 2 290 004 544` (~2,29 mrd). `usedStorage` ~9,5 GB.
- **Lisens:** `license: apache-2.0` i både metadata og README. "Apache-2.0 license, free for commercial use." ✅
- **Norsk:** `language:`-lista inneholder `no`, og READMEs "Supported Languages (30)" lister **"Norwegian"** eksplisitt. Dette er en ekte, dokumentert språkdeklarasjon — ikke flerspråklig generalisering.
- **Uttrykk:** Voice Design ved å skrive stemmebeskrivelse i parentes foran teksten: `"(A young woman, gentle and sweet voice)Hello..."`. Controllable Cloning: `"(slightly faster, cheerful tone)...(reference_wav_path=...)"`. Ultimate Cloning med referanse + transkript. Kontekstbevisst prosodi. **Men:** ingen dokumenterte diskrete latter-/lydeffekt-tokens. Latter må i så fall komme fra voice-design-teksten ("laughing warmly") — det er *ikke* det samme som Higgs/Fish sin token-styring.
- **Streaming:** `for chunk in model.generate_streaming(text=...)` — eksplisitt i README. RTF ~0,30 på RTX 4090, ~0,13 med Nano-VLLM.
- **Arkitektur:** "Tokenizer-free Diffusion Autoregressive (LocEnc → TSLM → RALM → LocDiT)", MiniCPM-4-backbone, AudioVAE V2 (16 kHz inn → 48 kHz ut), LM-tokenrate 6,25 Hz, maks 8 192 tokens, bf16.
- **Kjøretid:** `pip install voxcpm`; krever Python ≥3.10, PyTorch ≥2.5.0, **CUDA ≥12.0** (det er en *dokumentasjonsforutsetning*, ikke nødvendigvis en teknisk låsing — se GGUF-veien). Nano-VLLM for akselerasjon. GGUF: `DennisHuang648/VoxCPM2-GGUF` (llama.cpp-omni, `-DGGML_VULKAN=ON`, `--stream`-flagg; BaseLM Q8_0 ~1,6 GB + Acoustic F16 ~1,7 GB) og `cstr/voxcpm2-GGUF` (CrispASR; f16 4,63 GB, q8_0 2,83 GB, q4_k ~1,5 GB). Begge er **tredjepartskonverteringer**, ikke offisielle.
- **VRAM:** utgiver oppgir **~8 GB**. Det passer B580 12 GB og 4080 16 GB med margin.
- **Intel Arc:** Ingen direkte uttalelse fra OpenBMB. Men `-DGGML_VULKAN=ON` i llama.cpp-omni er dokumentert, og `cstr/voxcpm2-GGUF` refererer til testing på "Intel B390" med Vulkan-spesifikke kvantiseringsrecipes. Det er indirekte men konkret Arc-evidens.
- **Norsk kvalitet:** Ingen norsk lydprøve funnet i primærkilden. Demo-siden `openbmb.github.io/voxcpm2-demopage` er ikke gjennomgått per språk — **UBEKREFTET** om det finnes norsk der.
- **Modenhet:** 🟢 Sterk. Aktiv utvikling, 974k nedlastinger, `voxcpm` på PyPI, ReadTheDocs, finetuning-støtte (LoRA med 5–10 min lyd — relevant for norsk finpuss senere). Kjente problemer (utgivers egne): "Voice Design and Style Control results may vary between runs; generating 1–3 times is recommended"; ustabilitet ved svært lange eller svært uttrykksfulle input.

### 3.2 Zyphra/ZONOS3-Mini — Arc- og Android-kandidaten

- **Repo/versjon:** `Zyphra/ZONOS3-Mini`, opprettet **2026-11-09**, `lastModified` 2026-11-17. 229 419 nedlastinger, 678 likes. Teknisk rapport arXiv 2611.16525.
- **Størrelse:** 800M totalt, **~100M aktive per token** (latent MoE, 64 eksperter, top-2 fra lag 1). HF-API `gguf.total = 886 342 504`, `totalFileSize = 663 491 840` (~663 MB).
- **Lisens:** **Apache-2.0** ✅ (metadata + README + `-transformers`-repoet).
- **Norsk:** `language:` inneholder `no`. READMEs språk-tabell: "Northern Europe | Swedish, Danish, **Norwegian**, Finnish". Sterkere enn som så: repoet har en **dedikert norsk språkhode-fil** `web/laci/zonos3_mini_heads_no.json` blant 43 per-språk-hoder. Det antyder reell språktilpasning, ikke bare generisk flerspråklighet.
- **Uttrykk:** Voice cloning fra klipp (inntil 60 s) eller 192-d MECT-B2 speaker-embedding; 27 standardstemmer i `gguf/voices/`. Dokumenterte akustiske kontroller: **loudness (LUFS, 10 bøtter), båndbredde f_max (10 bøtter), taletempo (UTF-8 byte/s, 30 bøtter)**. READMEs prosa hevder "Steer emotion, pace and delivery down to individual words" — men **emosjon er ikke i kontrolltabellen**. Det er en reell uoverensstemmelse mellom markedsføring og spesifikasjon → **UBEKREFTET**. Ingen latter-/sfx-tokens.
- **Streaming:** "A causal multi-resolution iSTFT head renders the frames to 44.1 kHz audio **as they are produced**" — arkitektonisk sann streaming, ikke bare chunking. Målt: **80 ms median tid-til-første-lyd** ved 8 samtidige forespørsler på H100; 457 sekunder lyd per sekund i topp gjennomstrømning.
- **Kjøretid — dette er poenget:** Zyphras egne runtimes i GitHub-repoet deler ett HTTP-API: "a CUDA server for NVIDIA GPUs, an MLX server for Apple Silicon, **a C++/ggml server and CLI (CPU, CUDA, Metal or Vulkan)**, and the in-browser WebGPU build." I tillegg `Zyphra/ZONOS3-Mini-transformers` (native `transformers`, ingen `trust_remote_code`) og SGLang-Omni-server.
- **VRAM:** ~1,6 GB bf16 for 800M (est.), GGUF 663 MB. Ekstremt romslig på begge GPU-er. 44,1 kHz ut, 15 Hz frames, 10 kodebøker × 4 096.
- **Intel Arc:** ✅ **Vulkan er dokumentert i offisiell runtime** (C++/ggml-server). I tillegg WebGPU i nettleser — som på sikt er relevant for Android/nettbrett. Dette er den eneste modellen i undersøkelsen med Arc-støtte fra utgiver.
- **Norsk kvalitet:** ZTTS2-Eval dekker 35 språk / 20 in-the-wild, men jeg har ikke kunnet lese ut norsk-spesifikke tall fra primærkilden → **UBEKREFTET**. Ingen norsk stemme blant de 27 standardstemmene (de er en/fr/de/hi/it/ko/zh/pt/es/te), så norsk krever enten cloning eller den norske head-fila.
- **Modenhet:** 🟠 **19 dager gammel på kartleggingstidspunktet.** Høy oppside, høy risiko. Ingen community-erfaring å lene seg på ennå.

### 3.3 ResembleAI/chatterbox — beste norske måling, død plattform

- **Repo/versjon:** `ResembleAI/chatterbox`, opprettet 2025-04-24. Multilingual **V3** lansert 2026-06-10 (`t3_model="v3"` i `ChatterboxMultilingualTTS.from_pretrained`). 2 980 286 nedlastinger.
- **Størrelse:** 500M (Llama-basert backbone), "0.5B Llama backbone". V3 beholder samme størrelse — forbedringene er data/treningsregime, ikke parametere. Treningsdata økt fra 25,6k til 36,7k timer.
- **Lisens:** **MIT** ✅.
- **Norsk:** To uavhengige primærkilder: (a) metadata `no` + README "Norwegian" i 23-språkslista; (b) Resemble-bloggen 2026-06-10 som lister Norwegian som språk #14 av 25 **og** plasserer norsk i CER-båndet "roughly 1% to 5% CER … These are languages where v3 is production-ready for general use". Dette er den eneste kvantifiserte norske kvalitetsmålingen fra en utgiver i hele undersøkelsen. Metode: 100 samples per språk, transkribert med `whisper-large-v3`, CER mot kildetekst. Utgiver presiserer selv at CER måler forståelighet/stabilitet, **ikke** prosodi eller uttrykk.
- **Uttrykk:** `exaggeration` (0–1+) og `cfg_weight` er kjernefunksjonene; "first open source TTS model to support emotion exaggeration control". Voice cloning fra referanseklipp. **Viktig nyanse:** de native paralingvistiske taggene (`[laugh]`, `[chuckle]`, `[cough]`) finnes **bare i Chatterbox-Turbo (350M) og Nano (110M), som er engelsk-only**. Multilingual V3 har dem ikke. Så for norsk får du exaggeration, ikke diskret latter.
- **Streaming:** Ingen streaming-API i `chatterbox-tts`. Bloggen oppgir TTFB <300 ms og RTF ≈5 på H100 for "our unoptimized PyTorch implementation" — det er en latensmåling på en hel ytring, ikke en chunk-API. **UBEKREFTET** om det finnes reell inkrementell generering.
- **VRAM:** ikke oppgitt. 500M bf16 ≈ 1 GB vekter + HiFT-GAN-vocoder + aktiveringer → realistisk 2–3 GB (est.).
- **Intel Arc:** ✅ Dokumentert — men av tredjepart. Voicebox v0.4-dokumentasjonen sier "Windows + Intel Arc → PyTorch XPU (IPEX). New in 0.4 — works with Arc A-series and B-series", og "All PyTorch-based engines work on XPU. Performance is generally between CPU and CUDA — expect ~2-3x speedup over CPU for the larger models." B580 = Battlemage = B-serien. Merk: ~2–3× over CPU er *beskjedent*, ikke CUDA-klasse.
- **Norsk kvalitet / lydprøver:** `resemble-ai.github.io/chatterbox_demopage/` og HF Space `ResembleAI/Chatterbox-Multilingual-TTS`. Norsk-spesifikk prøve ikke verifisert → **UBEKREFTET**.
- **Modenhet:** 🔴 **Kritisk funn.** GitHub-README: "**As of August 2026, Chatterbox is retired research and is no longer maintained.** Resemble AI does not sell text-to-speech … this repository is not a Resemble AI product. The code stays public as an archive under the MIT license, with no support, updates, or paid tier." Resemble har pivoteret til deepfake-deteksjon. Det betyr: ingen sikkerhetsfikser, ingen nye språk, ingen hjelp ved problemer. For et familieprodukt med personvern- og sikkerhetskrav er dette en reell risiko.
- **Slektninger:** `chatterbox-turbo` (350M, engelsk, MIT, native `[laugh]`-tags, har **ONNX-variant** `ResembleAI/chatterbox-turbo-ONNX`), `chatterbox-nano` (110M, engelsk, "3x faster than realtime on 8 CPU cores"), `chatterbox-flash` (block-diffusion, engelsk). Nano/Turbo er arkitektonisk interessante for Android, men språklig ubrukelige for norsk.

### 3.4 bosonai/higgs-tts-3-4b — beste norske påstand og beste uttrykk, feil lisens

- **Repo:** `bosonai/higgs-tts-3-4b`. Backbone ~4 mrd (36 lag, hidden 2560, GQA 32/8), 24 kHz, 25 fps, 8 kodebøker × 1 026.
- **Lisens:** "**Boson Higgs TTS 3 Research and Non-Commercial License**". Klart sitert: "Released for research and non-commercial use … Production, hosted APIs, embedding in a product/service, or reselling the model requires a separate commercial license." Det finnes en **Creator Use Grant** (gratis monetisert innhold med kreditering), men den dekker uttrykkelig *ikke* "embedding the model in a product or application". ❌ for Nimay.
- **Norsk:** Sterkeste påstand i hele feltet. README deler 102 språk i to tiers; **Norwegian står i "WER/CER under 5 — polished, production-quality (85)"**. Det er en utgiverpåstand jeg ikke har kunnet etterprøve på norsk selv → **UBEKREFTET i praksis**, men det er den klareste deklarasjonen som finnes.
- **Uttrykk:** 🥇 Best i klassen. **21 emosjonstokens** (`<|emotion:amusement|>`, `anger`, `sadness`, `surprise`, `affection` …), **3 stil** (`singing`, `shouting`, `whispering`), **9 lydeffekter** inkl. `<|sfx:laughter|>`, `crying`, `sigh`, `sneeze`, og 10 prosoditokens (`pause`, `pitch_low`, `speed_fast`, `expressive_high`). Regel: hver `<|sfx:*|>` må pares med onomatopoetikon (`<|sfx:laughter|>Haha`) fordi den skrevne lyden gir modellen akustisk holdepunkt. Dette er nøyaktig den "latter og følelser"-mekanismen Nimay-spesifikasjonen etterspør.
- **Streaming:** SSE via SGLang-Omni (`"stream": true`, base64-WAV-chunks), "sub-second time-to-first-audio".
- **Kjøretid:** SGLang-Omni (`sgl-omni serve`) eller vLLM-Omni (`vllm-omni serve`). Docker `lmsysorg/sglang-omni:dev`. Begge er CUDA-sentriske. 4B bf16 ≈ 8 GB vekter (est.) + KV-cache.
- **Intel Arc:** Ikke dokumentert. ❌/⚠️
- **Modenhet:** 🟡 Ny (2026), aktiv, grundig dokumentert (`PROMPTING.md`, cookbook, vLLM-recipe). Åpenbar Benchmark-referanse.

### 3.5 fishaudio/s2-pro — best uttrykk, uaktuell lisens

- **Repo:** `fishaudio/s2-pro`, opprettet 2026-03-09, `lastModified` 2026-03-11. 33 736 nedlastinger, 1 537 likes. `safetensors.parameters.BF16 = 4 561 852 416` (~4,56 mrd). Filer: 2 safetensors-shards, `codec.pth`.
- **Lisens:** `license_name: fish-audio-research-license`. **Gated** med obligatorisk avkrysning: "I agree to use this model for non-commercial use ONLY". README: "Research and non-commercial use is permitted free of charge. Commercial use requires a separate license from Fish Audio." ❌
- **Norsk:** `no` **og** `nn` (nynorsk!) i metadata; README lister `no`, `nn` blant "Other supported languages". Merk at norsk ligger i Tier 3 ("other"), ikke Tier 1/2 — kvalitetsforventningen bør justeres deretter.
- **Uttrykk:** 🥇 Sverm av fritekst-tags, ikke en fast liste: "15,000+ unique tags supported". Eksempler fra kortet: `[laughing]`, `[chuckle]`, `[laughing tone]`, `[chuckling]`, `[sigh]`, `[exhale]`, `[inhale]`, `[clearing throat]`, `[panting]`, `[screaming]`, `[whisper]`, `[singing]`, `[angry]`, `[sad]`, `[surprised]`, `[delight]`, `[audience laughter]`, `[pause]`, `[emphasis]`. Dette er den rikeste uttrykkspaletten som finnes i åpne vekter.
- **Arkitektur:** Decoder-only transformer + RVQ-kodek (10 kodebøker, ~21 Hz), **Dual-AR**: Slow AR 4 mrd (tidssakse, primær semantisk kodebok) + Fast AR 400M (9 residual-kodebøker per steg).
- **Streaming:** SGLang-basert motor; RTF 0,195 og TTFA ~100 ms på H200; 3 000+ akustiske tokens/s. Strukturelt isomorf med LLM-er, arver continuous batching/paged KV/CUDA graphs.
- **Intel Arc:** ⚠️ UBEKREFTET. SGLang er CUDA-fokusert. En fellesskaps-FP8-variant (`drbaph/s2-pro-fp8`) finnes, men det hjelper ikke på Arc.
- **Modenhet:** 🟡 Aktiv, godt dokumentert, men lisensen gjør den uinteressant for Nimay utover referanse.

### 3.6 fishaudio/drama-3 — for stor

- **Størrelse:** "**35B parameters, 3B active per token**: MoE text backbone with hybrid (full + linear) attention", **FP8 MoE-eksperter** + bf16 rest. Det er ~35 GB vekter i FP8. Passer ikke 12 GB eller 16 GB. ❌
- **Norsk:** `no` + `nn` i metadata. ✅ på papiret.
- **Uttrykk:** Punkt-tags som `[sighs]`, `[laughs]`; 16 høyttalerroller (`<|speaker:0|>`…`<|speaker:15|>`); "editing as continuation" via `previous_takes`.
- **Streaming:** SGLang-Omni/vLLM-Omni; TTFA p50 88,9 ms, RTF 0,131 ved samtidighet 1 på H200.
- **Lisens:** "Fish Audio Community License" (`LICENSE`). Vilkårene er ikke gjennomgått i detalj → **UBEKREFTET** om kommersiell bruk er tillatt.
- **Konklusjon:** Feil størrelsesklasse for lokal familieassistent. Noter som "hva som er mulig om 2–3 år på 24 GB".

### 3.7 microsoft/VibeVoice — diskvalifisert på to grunnlag

- **VibeVoice-1.5B:** `language: [en, zh]`. Eksplisitt: "**Unsupported language** – the model is trained only on English and Chinese data; outputs in other languages are unsupported and may be unintelligible or offensive." ❌ norsk.
- **VibeVoice-Realtime-0.5B:** `language: [en]`. Ni tilleggsspråk tilbys (de, fr, it, ja, ko, nl, pl, pt, es) — **norsk er ikke blant dem**. "The model is currently intended for English speech only". ❌
- **Produktblokkering (begge):** "Embedded an **audible disclaimer** (e.g. 'This segment was generated by AI') automatically into every synthesized audio file." Pluss imperceptibelt vannmerke og "Logged inference requests (hashed)". For en familieassistent som skal snakke tusenvis av ganger om dagen er en påtvunget hørbar AI-advarsel i hver ytring fullstendig diskvalifiserende. I tillegg: "We do not recommend using VibeVoice in commercial or real-world applications".
- **Likevel verdt å merke:** Realtime-variantens ~300 ms første-lyd og "streaming text input" (kan begynne å snakke fra LLM-ens første tokens) er den beste interaksjonsarkitekturen jeg har sett. Det er et designmål for Nimay, ikke en modell å bruke.

### 3.8 Qwen/Qwen3-TTS-12Hz — best streaming, feil språk

- **Familie:** `Qwen3-TTS-12Hz-1.7B-CustomVoice` / `-VoiceDesign` / `-Base`, og `0.6B-CustomVoice` / `-Base`. Pluss `Qwen3-TTS-Tokenizer-12Hz`.
- **Lisens:** **Apache-2.0** ✅ (metadata).
- **Språk:** "Qwen3-TTS covers 10 major languages (Chinese, English, Japanese, Korean, German, French, Russian, Portuguese, Spanish, and Italian)". **Norsk er ikke nevnt noe sted.** ❌
- **Streaming:** Sterkeste i feltet på papiret: "**Extreme Low-Latency Streaming Generation** … output the first audio packet immediately after a single character is input, with end-to-end synthesis latency as low as **97ms**". Dual-Track hybrid streaming, ett model tar både streaming og ikke-streaming.
- **Uttrykk:** Instruksstyrt (`instruct="用特别愤怒的语气说"` / "Speak in an incredulous tone, but with a hint of panic"). VoiceDesign fra naturlig beskrivelse. 9 premium-stemmer (Vivian, Serena, Uncle_Fu, Dylan, Eric, Ryan, Aiden, Ono_Anna, Sohee) — alle knyttet til zh/en/ja/ko.
- **Fare for Arc:** README anbefaler "**FlashAttention 2** to reduce GPU memory usage" med `attn_implementation="flash_attention_2"` i alle kodeeksempler. FA2 er CUDA-only. På XPU/Vulkan må man fjerne dette og falle tilbake til SDPA/eager — det går, men koster VRAM og hastighet. Dette er en konkret felle verdt å notere for alle PyTorch-modeller.
- **VRAM:** 1,7B bf16 ≈ 3,4 GB (est.).
- **Konklusjon:** Arkitektonisk forbilde for streaming, men språklig uaktuell. Overvåk om Qwen utvider språklista.

### 3.9 FunAudioLLM/Fun-CosyVoice3-0.5B-2512

- **Lisens:** **Apache-2.0** ✅. Utgitt 2025/12 (roadmap).
- **Språk:** metadata `[zh, en, fr, es, ja, ko, it, ru, de]` — 9 språk, "18+ Chinese dialects/accents". **Ingen norsk.** ❌
- **Streaming:** "**Bi-Streaming**: Support both text-in streaming and audio-out streaming, and achieves latency as low as **150ms**". Sterk.
- **Uttrykk:** Instruct (språk, dialekt, emosjoner, hastighet, volum), `[breath]`-tokens, pronunciation inpainting (Pinyin/CMU), tekstnormalisering uten vanlig frontend.
- **Praktisk hinder:** Installasjon krever conda + Python 3.10 + `third_party/Matcha-TTS` submodul, og `ttsfrd`-hjulet er `linux_x86_64`-only (`ttsfrd-0.4.2-cp310-cp310-linux_x86_64.whl`). På Windows må man kjøre uten ttsfrd (wetext-fallback). Det er gjennomførbart, men friksjonsfullt.
- **Konklusjon:** Uaktuell på språk. Interessant som referanse for bi-streaming-arkitektur.

### 3.10 IndexTeam/IndexTTS-2.5

- **Lisens:** `bilibili Model Use License` ⚠️ (vilkår ikke gjennomgått → UBEKREFTET).
- **Språk:** "supports **Chinese, English, Japanese, Spanish and Arabic**" — 5 språk, **ikke norsk**. ❌
- **Uttrykk:** Emosjonsvektor med 8 flyttall i rekkefølgen `[happy, angry, sad, afraid, disgusted, melancholic, surprised, calm]` — elegant og forutsigbart API. Pluss `duration_factor` (0,5–2,0) og Pinyin/CMU/Kana-uttalestyring.
- **Krav:** "Requires Python 3.10–3.11, an **NVIDIA GPU**, and roughly **6 GB of VRAM**". ❌ for Arc.
- **Kjent begrensning (utgivers egen):** "Long text is split into segments and the pieces are concatenated with a short silence, so prosody is not modelled across a segment boundary." Det er en direkte svakhet for en samtalepartner som skal si lengre setninger.

### 3.11 hexgrad/Kokoro-82M — referansen for "enkel"

- **Lisens:** Apache-2.0 ✅. v1.0 publisert **2025-01-27**. 82M parametere, StyleTTS2 + ISTFTNet, "Decoder only: no diffusion, no encoder release".
- **Språk:** README-metadata sier `en`, men VOICES.md viser 9 språk med stemmer: **en-US (20), en-GB (8), japansk (5), mandarin (8), spansk (3), fransk (1), hindi (4), italiensk (2), pt-BR (3)**. **Norsk finnes ikke.** ❌
- **Uttrykk:** Ingen. `speed`-parameter og valg av stemme. Utgiver advarer selv: "Support for non-English languages may be absent or thin due to weak G2P and/or lack of training data."
- **Verdt å merke:** Utgiver dokumenterer ærlig at kokoro bruker `espeak-ng`-fallback for G2P — og espeak-ng *har* norsk (`nb`). Det betyr at man teknisk kan presse norsk ut av Kokoro via espeak-fonemer, men kvaliteten vil være dårlig fordi modellen aldri har hørt norsk. Dette er den klassiske fellen: G2P-støtte ≠ modellstøtte. **Ikke gjør det.**
- **Konklusjon:** Behold som referanse for hva "enkel" betyr (82M, CPU-realtid, Apache). Ikke som norsk kandidat.

### 3.12 kyutai/tts-1.6b-en_fr og kyutai/pocket-tts

- **tts-1.6b-en_fr:** Lisens **CC-BY-4.0** ✅. "This model is actually **1.8B parameters**, not 1.6B as the name might suggest." Backbone 1B + depth transformer 600M. Mimi-kodek, 12,5 Hz, 32 auditokens per frame. **Native streaming:** "starts to output audio as soon as the first few words from the text have been given as input" — det er den reneste streaming-arkitekturen i feltet. Tekst er skiftet 16 steg (1,28 s) relativt til lyd.
- **Språk:** "Language(s) (NLP): **English and French**". ❌ norsk.
- **Uttrykk:** "does not support Classifier Free Guidance (CFG) directly, but was trained with **CFG distillation**". Stemmekondisjonering **kun** via forhåndsberegnede embeddings i `kyutai/tts-voices` — "we preferred to restrict the voice cloning ability to the use of pre-computed voice embeddings". Bevisst designvalg; ingen zero-shot cloning. Ingen vannmerking (bevisst, med begrunnelse).
- **kyutai/pocket-tts:** HF returnerer **HTTP 401 — "Access to model kyutai/pocket-tts is restricted."** Jeg kan ikke verifisere lisens, språk, størrelse eller funksjoner. **UBEKREFTET** på alle punkter. Må undersøkes separat med autentisert tilgang.

### 3.13 sesame/csm-1b

- HF returnerer **HTTP 401 — "Access to model sesame/csm-1b is restricted."** Alt er **UBEKREFTET**: lisens, språk, størrelse, kjøretid.
- Det eneste verifiserbare jeg fant: Higgs TTS 2-kortet refererer til `Sesame csm-1B` i EmergentTTS-Eval med vinnrate 15,96 % (emosjoner) og 31,78 % (spørsmål) mot gpt-4o-mini-tts — det vil si klart svakest i det feltet. Det er en indikasjon på at CSM ikke er konkurransedyktig på uttrykk, men det er en andreskildring, ikke en primærkilde.
- Kjent fra omtale (ikke verifisert her): CSM er bygget på Llama-3.2-1B + Mimi, engelsk-fokusert. **Må verifiseres med token før den avskrives formelt.**

### 3.14 Piper / rhasspy — dagens baseline, verifisert

- **Repo:** `rhasspy/piper-voices`, **MIT** ✅. `language:` omfatter `no` blant 35 språk.
- **Verifisert filstruktur** (HF tree-API):
  - `no/no_NO/nvcc/` (nynorsk-basert)
  - `no/no_NO/talesyntese/medium/` med `no_NO-talesyntese-medium.onnx` = **63 221 984 byte**, `no_NO-talesyntese-medium.onnx.json` (6 256 B), `MODEL_CARD` (453 B), `ALIASES` (22 B), `samples/`
- Det bekrefter at `no_NO-talesyntese-medium` — som OMP Bridge bruker i dag — er en ekte, vedlikeholdt artefakt med norsk talesyntese.
- **Egenskaper:** VITS-basert, ONNX Runtime, CPU-only i praksis, ~realtid på moderne CPU. **Ingen** emosjon, **ingen** stemmekloning, **ingen** setningsintern streaming. Fonemstyring via espeak-ng.
- **Rolle i Nimay:** Dette er fallback og "alltid tilgjengelig"-laget. Det er også den eneste løsningen som beviselig fungerer på Arc B580 *i dag* uten noe GPU-arbeid. Behold den.
- **Norsk kvalitet:** `.../medium/samples/` inneholder lydprøver — **verifiserbart og bør lyttes til** som referansepunkt for hva "akseptabel norsk" betyr i prosjektet.

---

## 4. Norsk evidens

Denne seksjonen er kjernen i oppgaven. Jeg skiller strengt mellom hva som er **dokumentert**, hva som er **indisium**, og hva som er **ønske**.

### (a) Dokumentert norskstøtte — utgiver deklarerer `no` eksplisitt

| Modell | Hva som er dokumentert | Styrke | Kilde |
|---|---|---|---|
| **bosonai/higgs-tts-3-4b** | Norwegian oppført i tier "WER/CER under 5 — polished, production-quality (85)" av 102 språk | ⭐⭐⭐ Sterkest påstand (men non-commercial, og ikke etterprøvd av meg) | [model card](https://huggingface.co/bosonai/higgs-tts-3-4b) |
| **ResembleAI/chatterbox V3** | Norwegian som språk #14 av 25; **CER 1–5 %** målt med 100 samples/språk + whisper-large-v3; "production-ready for general use" | ⭐⭐⭐ Eneste *kvantifiserte* norske måling. Men: utfaset, og CER måler ikke prosodi | [blogg 2026-06-10](https://www.resemble.ai/resources/chatterbox-multilingual-v3-tts-with-embedded-watermarking-for-25-languages), [model card](https://huggingface.co/ResembleAI/chatterbox) |
| **openbmb/VoxCPM2** | `no` i metadata **og** "Norwegian" i "Supported Languages (30)" | ⭐⭐ Ren deklarasjon, ingen norsk metrikk | [model card](https://huggingface.co/openbmb/VoxCPM2) |
| **Zyphra/ZONOS3-Mini** | `no` i metadata, "Norwegian" under Nord-Europa, **dedikert `zonos3_mini_heads_no.json`** | ⭐⭐ Deklarasjon + språkspesifikk artefakt i repoet | [model card](https://huggingface.co/Zyphra/ZONOS3-Mini), [transformers-port](https://huggingface.co/Zyphra/ZONOS3-Mini-transformers) |
| **fishaudio/s2-pro** | `no` **og** `nn` i metadata; oppført blant "Other supported languages" (Tier 3) | ⭐ Deklarasjon, men lav tier + non-commercial | [model card](https://huggingface.co/fishaudio/s2-pro) |
| **fishaudio/drama-3** | `no` **og** `nn` i metadata | ⭐ Deklarasjon, men 35B — ubrukelig lokalt | [model card](https://huggingface.co/fishaudio/drama-3) |
| **rhasspy/piper-voices** | `no` i metadata + faktisk ONNX-fil `no_NO-talesyntese-medium.onnx` (63 MB) + `no/no_NO/nvcc/` | ⭐⭐⭐ Filsystembevis, ikke bare påstand | [repo](https://huggingface.co/rhasspy/piper-voices) |

### (b) Indisier — flerspråklig generalisering, ikke norsk-trening

| Kilde | Indisium | Vekt |
|---|---|---|
| **akhbar/chatterbox-tts-norwegian** | Community-finetune av Chatterbox på **~6000 timer** norsk lyd "spanning many dialects in addition to Bokmål and Nynorsk". Metadata: `no`, `nb`, `nn`. Har norske lydprøver i kortet (Arnulf Øverland-tekst, mannlig/kvinnelig stemme, ulike exaggeration/cfg/temp). **Men:** lisens er "NonCommercial-Personal-Educational 1.0.0" + betalt kommersiell lisens, og kjent begrensning: "The model does not handle longer text inputs". | **Sterkt teknisk indisium** på at Chatterbox-arkitekturen bærer norsk godt. Viser også at 6000 t norsk er nok til en brukbar finetune — en konkret plan for Nimay. Lisensen blokkerer direkte bruk, men *metoden* er reproduserbar. [kilde](https://huggingface.co/akhbar/chatterbox-tts-norwegian) |
| **VoxCPM2 GGUF-konverteringer** | `cstr/voxcpm2-GGUF` lister `no` blant 30 språk og beskriver "Norwegian" i språklista. Tredjepart som har konvertert og *testet* modellen — ikke bare kopiert metadata. | Middels. [kilde](https://huggingface.co/cstr/voxcpm2-GGUF) |
| **Piper `no_NO/nvcc`** | Nynorsk-basert stemme i tillegg til `talesyntese`. Viser at norsk TTS-økosystem har hatt reell dekning i mange år. | Middels som *markedssignal*, ikke som kvalitetsbevis. |
| **espeak-ng har `nb`** | Gjør at *hvilken som helst* fonembasert TTS teknisk kan uttale norsk. | **Lav — og farlig.** Se advarsel under (c). |
| **Fravær av norsk i "hype"-modellene** | Qwen3-TTS (10 språk), CosyVoice3 (9), IndexTTS-2.5 (5), VibeVoice (en/zh), Kokoro (9), Kyutai (en/fr) — **ingen** har norsk. Det er et konsistent mønster: norsk er ikke i treningsdataene til de store aktørene. | **Viktig negativt indisium.** Det forklarer hvorfor de norskdeklarerende modellene er de mindre/nyere aktørene (OpenBMB, Zyphra, Resemble, Fish, Boson). |

### (c) Rent ønske — ikke evidens

- ❌ **"Den er flerspråklig, så den kan sikkert norsk."** Dette er feil resonnement og hovedfellen i hele feltet. VibeVoice-Realtime sier det eksplisitt: "other languages may produce unpredictable results". Kokoro sier: "Support for non-English languages may be absent or thin due to weak G2P". Enhver modell som ikke lister `no` må antas å ikke kunne norsk.
- ❌ **"espeak-ng har norsk, så vi kan bare bytte G2P."** Fonemene blir riktige; aksenten, prosodien og rytmen blir feil, fordi modellen aldri har sett norsk lyd. Dette gir "forståelig, men tydelig utenlandsk" tale — ikke en familieassistent man vil ha i stua.
- ❌ **"Voice Design kan sikkert gjøre norsk hvis jeg beskriver det."** VoxCPM2s voice design styrer *timbre og stil*, ikke *språk*. Å skrive "(Norwegian woman)" gir ikke norsk fonologi med mindre språket allerede er i modellen.
- ❌ **"CER 1–5 % betyr at norsk er ferdig."** Resemble presiserer selv: "CER … does not measure prosody, speaker similarity, or expressive delivery". Lav CER = forståelig og stabilt, ikke nødvendigvis *naturlig*. Norsk er et tonespråk-aktig språk med distinkt rytme (og to skriftnormer); prosodi er nettopp det CER ikke fanger.
- ❌ **"Higgs TTS 3 ligger under 5 % WER på norsk, så da er vi ferdige."** To forbehold: tallet er en utgiverpåstand jeg ikke har etterprøvd, og lisensen forbyr produktbruk uansett.
- ❌ **"Vi kan bare finetune på norsk selv."** Mulig — VoxCPM2 støtter LoRA med 5–10 min lyd, og akhbar-prosjektet viser at Chatterbox bærer 6000 t norsk. Men: dette er *prosjektarbeid*, ikke en installasjonsoppgave, og krever et norsk tale-datasett med ryddig lisens. Det er en egen beslutning.

### Samlet norsk-dom

**Det finnes ikke én modell som er bevist god på norsk, kommersielt lisensiert, uttrykksfull og lettvekts på samme tid.** Nærmest kommer:

- **VoxCPM2** — alt på plass *på papiret*; norsk kvalitet er udokumentert i praksis.
- **ZONOS3-Mini** — alt på plass på papiret + beste Arc/Android-vei; norsk kvalitet udokumentert og modellen er 19 dager gammel.
- **Chatterbox V3** — best norsk dokumentasjon; død plattform.

**Anbefaling:** Test VoxCPM2 og ZONOS3-Mini på norsk *før* noe annet besluttes. All videre planlegging bør henge på en konkret norsk lyttetest (se §6, T1).

---

## 5. Hva vi ikke vet

Åpne spørsmål som må lukkes før en beslutning, sortert etter hvor mye de koster å få svar på.

**Kritiske hull:**

1. **Hvordan høres VoxCPM2 faktisk ut på norsk?** Ingen norsk lydprøve er verifisert. Dette er det enkeltspørsmålet som avgjør mest. Krever en kjøring.
2. **Hvordan høres ZONOS3-Mini ut på norsk?** Samme. I tillegg: virker den norske head-fila (`heads_no.json`) faktisk, eller er den en artefakt av treningspipelinen? Krever en kjøring.
3. **Er ZONOS3-Minis "emosjonsstyring per ord" reell?** READMEs prosa sier det; kontrolltabellen lister bare loudness/båndbredde/tempo. Enten er prosaen markedsføring, eller så ligger emosjon i `gguf/steer.gguf` + `web/laci/`-hodene uten å være dokumentert i tabellen. **UBEKREFTET — må testes.**
4. **Kan VoxCPM2 kjøre på Arc B580 uten CUDA?** Vulkan-veien via llama.cpp-omni er dokumentert *for bygget*, men ingen har rapportert VoxCPM2-tall på B580. `cstr`-repoet nevner "Intel B390" (en integrert Battlemage-brikke), ikke B580. Dedikert Arc med 12 GB er en annen sak.
5. **Hva er faktisk RTF på B580 vs 4080?** Alle utgiver-tall er fra H100/H200/4090. Voicebox antyder at XPU er "~2–3× over CPU" — det er *langt* fra CUDA. Om B580 gir RTF 0,5 på VoxCPM2, er den brukbar; om den gir RTF 3, er den ikke.

**Viktige hull:**

6. **Hva er lisensvilkårene for `fishaudio/drama-3` (Community License)?** Ikke lest i detalj. Sannsynligvis irrelevant pga. størrelse, men bør ikke antas.
7. **Hva er `kyutai/pocket-tts`?** Gated (401). Navnet antyder en lettvekts-modell egnet for enheter — potensielt svært relevant for Android. Må undersøkes med autentisert tilgang.
8. **Hva er `sesame/csm-1b` i dag?** Gated (401). Må verifiseres med token før den avskrives.
9. **Har Chatterbox Multilingual V3 reell streaming?** Ingen API funnet. Bloggens TTFB <300 ms er en latensmåling, ikke en chunk-API. Om Nimay trenger første lyd <300 ms, må dette avklares.
10. **Er `DennisHuang648/VoxCPM2-GGUF` og `cstr/voxcpm2-GGUF` troverdige nok?** Begge er enkeltvedlikeholder-prosjekter. `cstr` er usedvanlig grundig (numerisk validering, 234 faste transkripsjoner, SHA256-sjekksummer) — men også `cstr` rapporterer at Q4-kvantisering gir **8 av 22 korrekte kontroller**, altså kvalitetskollaps. Q8_0 er den trygge.


## 6. Konkrete installasjonshypoteser som kan testes

**Forbehold:** Ingenting under er kjørt. Alt er hypoteser formulert som etterprøvbare kommandoer. Ingen av dem endrer eksisterende installasjoner hvis de kjøres i isolerte virtuelle miljøer. **Ikke kjør `pip install` i det globale miljøet OMP Bridge bruker.**

### T0 — Først: benchmark dagens Piper som referanse

Ingen installasjon nødvendig; fila finnes allerede i Piper-repoet.

```powershell
# Referanseforståelse: hva betyr "akseptabel norsk" i dette prosjektet?
# Last kun ned denne ene ONNX-fila (~63 MB) som referanse, ikke hele repoet.
huggingface-cli download rhasspy/piper-voices `
  no/no_NO/talesyntese/medium/no_NO-talesyntese-medium.onnx `
  no/no_NO/talesyntese/medium/no_NO-talesyntese-medium.onnx.json `
  --local-dir .\research\ref\piper-no
```
Lytt til `no_NO-talesyntese-medium.onnx` og til `research/ref/piper-no/samples/` (om tilgjengelig). Noter: forståelighet, prosodi, "norskhet", hastighet. Dette er gulvet alle kandidater må slå.

---

### T1 — VoxCPM2 via PyTorch på RTX 4080 (CUDA) — primærtest

**Hypotese:** `pip install voxcpm` fungerer på Windows med CUDA 12+, laster ~2,3 mrd parametere i bf16 (~8 GB VRAM), og gir akseptabel norsk med `generate()`.

```powershell
# Isolert miljø — ikke rør OMP Bridge-miljøet
py -3.11 -m venv C:\Prosjekter\nimay-assistant\.venv\voxcpm
C:\Prosjekter\nimay-assistant\.venv\voxcpm\Scripts\Activate.ps1
python -m pip install -U pip
pip install voxcpm
# Forutsetning per model card: Python >=3.10, PyTorch >=2.5.0, CUDA >=12.0
```

Minimal norsk test (les: dette er den viktigste enkeltkjøringen i hele planen):

```python
from voxcpm import VoxCPM
import soundfile as sf

model = VoxCPM.from_pretrained("openbmb/VoxCPM2", load_denoiser=False)

tests = [
    # Nøytral norsk, med tall og dato (avslører tekstnormalisering)
    "Hei! Jeg heter Nimay, og jeg bor i Norge. Klokka er 14:30 den 28. november 2026.",
    # Emosjonell norsk — dette er selve testen på "uttrykksfull"
    "(a warm, cheerful Norwegian woman in her thirties, laughing softly) Åh, så gøy! Jeg ler nesten litt.",
    # Spørsmål og avbrytelse — typisk assistentdialog
    "Vent litt — mener du virkelig det? Det hadde jeg ikke trodd.",
]
for i, t in enumerate(tests):
    wav = model.generate(text=t, cfg_value=2.0, inference_timesteps=10)
    sf.write(f"no_test_{i}.wav", wav, model.tts_model.sample_rate)  # 48 kHz
```

Mål: (a) uttale av `æøå`, `kj`/`sj`/`skj`, tall og dato; (b) om setning 2 faktisk ler; (c) om setning 3 har spørreintonasjon; (d) tid-til-første-lyd.

Streaming-test:

```python
import numpy as np, soundfile as sf, time
chunks, t0 = [], time.perf_counter()
for chunk in model.generate_streaming(text="Hei, dette er en test av streaming på norsk."):
    if not chunks:
        print(f"Tid til første chunk: {time.perf_counter()-t0:.2f}s")
    chunks.append(chunk)
sf.write("no_stream.wav", np.concatenate(chunks), model.tts_model.sample_rate)
```

Voice-design-test på norsk (for å se om beskrivelsen faktisk styrer):

```python
model.generate(text="(en rolig, varm norsk mann i femtiårene) God morgen, skal du ha kaffe?",
               cfg_value=2.0, inference_timesteps=10)
```

**Fallgruve å sjekke:** om `voxcpm` drar inn `flash-attn` eller andre CUDA-only avhengigheter som feiler på Windows. Om det skjer, er det et signal om at GGUF-veien (T2) er riktigere.

---

### T2 — VoxCPM2 via ggml/Vulkan på Arc B580 — Arc-testen

**Hypotese:** `llama.cpp-omni` bygger med `-DGGML_VULKAN=ON` på Windows, og `voxcpm2-cli` kjører Q8_0 + Acoustic F16 (~3,3 GB) på B580 med akseptabel RTF.

Forutsetninger: CMake, Visual Studio Build Tools (C++), Vulkan SDK + oppdatert Intel Arc-driver.

```powershell
git clone https://github.com/tc-mb/llama.cpp-omni.git
cd llama.cpp-omni
cmake -B build -DCMAKE_BUILD_TYPE=Release -DGGML_VULKAN=ON
cmake --build build --target voxcpm2-cli -j
```

Vekter (kun ~3,3 GB totalt — merk at README-en har en linjebrytningsfeil i `huggingface-cli`-kommandoen, bruk denne rettede formen):

```powershell
huggingface-cli download DennisHuang648/VoxCPM2-GGUF `
  VoxCPM2-BaseLM-Q8_0.gguf VoxCPM2-Acoustic-F16.gguf `
  --local-dir .\models
```

```powershell
.\build\bin\voxcpm2-cli.exe -t "Hei, jeg heter Nimay, og jeg snakker norsk." `
  -o no_arc.wav .\models\VoxCPM2-BaseLM-Q8_0.gguf .\models\VoxCPM2-Acoustic-F16.gguf

# Med streaming
.\build\bin\voxcpm2-cli.exe -t "Testing av streaming." --stream `
  -o no_arc_stream.wav .\models\VoxCPM2-BaseLM-Q8_0.gguf .\models\VoxCPM2-Acoustic-F16.gguf
```

Mål: at Vulkan-device plukkes opp, VRAM-bruk under 12 GB, RTF, og om norsk kvalitet er lik CUDA-kjøringen. **Sjekk også Q8_0 mot Q4_k** — `cstr`-rapporten viser at Q4 kollapser kvaliteten, så ikke anta at Q4 er trygt for å spare VRAM.

Alternativ vei om Vulkan-bygget trøbler: `cstr/voxcpm2-GGUF` + CrispASR, som har eksplisitt Vulkan-recipe og Intel B390-erfaring.

---

### T3 — ZONOS3-Mini via PyTorch på 4080 — den raskeste norske testen

**Hypotese:** 800M/100M aktive parametere laster i ~1,6 GB bf16, og `transformers`-porten gir norsk tale uten `trust_remote_code`.

```powershell
py -3.11 -m venv C:\Prosjekter\nimay-assistant\.venv\zonos3
C:\Prosjekter\nimay-assistant\.venv\zonos3\Scripts\Activate.ps1
pip install -U pip
pip install "transformers>=5" torch torchaudio soundfile safetensors
pip install zyphra-textnorm   # for tall/dato/valuta slik modellen er trent
```

```python
from huggingface_hub import hf_hub_download
from safetensors.torch import load_file
from transformers import AutoModelForTextToWaveform, AutoProcessor

model_id = "Zyphra/ZONOS3-Mini-transformers"
processor = AutoProcessor.from_pretrained(model_id)
model = AutoModelForTextToWaveform.from_pretrained(model_id, device_map="auto")

voice = load_file(hf_hub_download(model_id, "voices/Savannah.safetensors"))
conversation = [{"role": "user", "content":
    "Hei! Jeg heter Nimay. Klokka er 14:30, og det koster 49 kroner."}]
inputs = processor.apply_chat_template(
    conversation, tokenize=True, return_dict=True,
    processor_kwargs={"speaker_reference_codes": [voice["codes"]]},
).to(model.device)

audio = processor.decode(model.generate(**inputs))
processor.save_audio(audio, "no_zonos3.wav")  # 44.1 kHz
```

Test emosjonspåstanden eksplisitt, siden den er UBEKREFTET:

```python
# Variér de dokumenterte kontrollene og se om de faktisk virker
# condition_edges ligger i params.json: loudness (LUFS), f_max, speaking rate
for rate in ("slow", "fast"):
    ...  # sett speaking-rate-bøtte og sammenlign varighet
```

Mål: norsk fonologi, om 44,1 kHz faktisk låter bedre enn Piper, RTF, og om kontrollene gjør noe.

---

### T4 — ZONOS3-Mini via Vulkan/ggml på Arc B580 — Arc/Android-sporet

**Hypotese:** Zyphras egen C++/ggml-server bygger med Vulkan og kjører GGUF-vektene (663 MB) på B580.

```powershell
git clone https://github.com/Zyphra/ZONOS3-Mini.git
cd ZONOS3-Mini
# Bygg C++/ggml-serveren med Vulkan (CPU, CUDA, Metal eller Vulkan støttes)
# Se repoets byggeinstruksjoner for eksakt cmake-flagg
```

Dette er den mest lovende Arc-veien fordi Vulkan er dokumentert *av utgiver*, ikke av en tredjepart. WebGPU-bygget (`web/`-shards i repoet) er verdt å prøve i Edge/Chrome på Windows — det er en direkte proxy for hva som er mulig på Android senere.

---

### T5 — Chatterbox Multilingual V3 som kvalitetsreferanse

Selv om plattformen er død, er V3 den eneste med en norsk CER-måling. Verdt én kjøring for å kalibrere forventningene.

```powershell
py -3.11 -m venv C:\Prosjekter\nimay-assistant\.venv\chatterbox
C:\Prosjekter\nimay-assistant\.venv\chatterbox\Scripts\Activate.ps1
pip install chatterbox-tts
```

```python
import torchaudio as ta
from chatterbox.mtl_tts import ChatterboxMultilingualTTS

m = ChatterboxMultilingualTTS.from_pretrained(device="cuda", t3_model="v3")
wav = m.generate(
    "Hei, jeg heter Nimay. (så gøy!) Jeg bor i Norge og snakker norsk.",
    language_id="no",          # <- norsk
    exaggeration=0.7,          # prøv 0.5 / 0.7 / 1.0
    cfg_weight=0.3,
)
ta.save("no_chatterbox_v3.wav", wav, m.sr)
```
Merk: `exaggeration` er den eneste uttrykkskontrollen her — ikke `[laugh]`-tags (de er Turbo/Nano, engelsk-only). Sammenlign direkte mot VoxCPM2 på samme tekst.

---

### T6 — Piper som alltid-tilgjengelig fallback (verifisering)

Om Nimay skal ha en garantert fungerende motor på B580 uten GPU-oppsett:

```powershell
pip install piper-tts
python -m piper --model .\research\ref\piper-no\no_NO-talesyntese-medium.onnx `
  --output_file piper_no.wav
```
Dette er den eneste løsningen som beviselig virker på Arc B580 i dag, uten Vulkan- eller XPU-arbeid.

---

### Ikke anbefalt (men fristende)

```powershell
# IKKE gjør dette:
# pip install qwen-tts          -> 10 språk, ingen norsk
# pip install indextts          -> krever NVIDIA, 5 språk
# chatterbox-nano på norsk      -> engelsk-only, 110M, men [laugh]-tags finnes
```

**Qwen3-TTS er spesielt fristende** fordi den har 97 ms streaming og Apache-2.0. Men den har ikke norsk, og alle kodeeksempler krever `attn_implementation="flash_attention_2"` som er CUDA-only. På Arc må man fjerne det og miste både VRAM- og hastighetsfordelen. Ikke bruk tid på den før Qwen utvider språklista.

---

## 7. Anbefalt neste steg (kort)

1. **Kjør T3 (ZONOS3-Mini) først.** Billigst: 663 MB–1,6 GB, `transformers` uten `trust_remote_code`, 44,1 kHz. Gir raskt svar på om en 100M-aktiv MoE kan norsk i det hele tatt.
2. **Kjør T1 (VoxCPM2) rett etter.** Større (8 GB) men mer moden. Sammenlign de to på *identisk* norsk tekstsett (nøytral / emosjonell / spørsmål / tall og dato).
3. **Kjør T2 (Vulkan på B580) på vinneren av T1/T3.** Dette avgjør om Arc er en reell plattform eller bare en teoretisk.
4. **Lytt til T0 (Piper) først**, så du har en kalibrert referanse for hva "akseptabel norsk" betyr før du hører de nye modellene. Uten den er det lett å bli blendet av 48 kHz og naturlig prosodi i feil språk.
5. **Utarbeid en norsk testprotokoll** (10–15 setninger: `æøå`, `kj`/`sj`/`skj`, tall, dato, klokke, pris, norske navn, spørsmål, latter, avbrytelse, lange setninger). Uten et fast sett er A/B-testing meningsløs.
6. **Ikke beslutte Android-arkitektur nå.** Men noter at ZONOS3-Mini har WebGPU + ggml-CPU som er den eneste veien som ikke forutsetter CUDA.

---

## 8. Kildeindeks

**Primærkilder — model cards (hentet 2026-11-28):**
- https://huggingface.co/openbmb/VoxCPM2/raw/main/README.md
- https://huggingface.co/fishaudio/s2-pro/raw/main/README.md
- https://huggingface.co/fishaudio/drama-3/raw/main/README.md
- https://huggingface.co/ResembleAI/chatterbox/raw/main/README.md
- https://huggingface.co/microsoft/VibeVoice-1.5B/raw/main/README.md
- https://huggingface.co/microsoft/VibeVoice-Realtime-0.5B/raw/main/README.md
- https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice/raw/main/README.md
- https://huggingface.co/FunAudioLLM/Fun-CosyVoice3-0.5B-2512/raw/main/README.md
- https://huggingface.co/bosonai/higgs-tts-3-4b/raw/main/README.md
- https://huggingface.co/bosonai/higgs-tts-2-3b-base/raw/main/README.md
- https://huggingface.co/Zyphra/ZONOS3-Mini/raw/main/README.md
- https://huggingface.co/Zyphra/ZONOS3-Mini-transformers/raw/main/README.md
- https://huggingface.co/IndexTeam/IndexTTS-2.5/raw/main/README.md
- https://huggingface.co/hexgrad/Kokoro-82M/raw/main/README.md
- https://huggingface.co/hexgrad/Kokoro-82M/raw/main/VOICES.md
- https://huggingface.co/kyutai/tts-1.6b-en_fr/raw/main/README.md
- https://huggingface.co/rhasspy/piper-voices/raw/main/README.md

**Primærkilder — GGUF / tredjepart:**
- https://huggingface.co/DennisHuang648/VoxCPM2-GGUF
- https://huggingface.co/cstr/voxcpm2-GGUF
- https://huggingface.co/akhbar/chatterbox-tts-norwegian

**Primærkilder — HF-API-metadata (datoer, parametere, nedlastinger):**
- https://huggingface.co/api/models/openbmb/VoxCPM2
- https://huggingface.co/api/models/fishaudio/s2-pro
- https://huggingface.co/api/models/Zyphra/ZONOS3-Mini
- https://huggingface.co/api/models?search=chatterbox&author=ResembleAI
- https://huggingface.co/api/models/rhasspy/piper-voices/tree/main/no/no_NO/talesyntese/medium

**Primærkilder — utgiverdokumentasjon og blogger:**
- https://www.resemble.ai/resources/chatterbox-multilingual-v3-tts-with-embedded-watermarking-for-25-languages — **norsk CER 1–5 %**, og "retired as of August 2026"
- https://github.com/resemble-ai/chatterbox — "retired research … no longer maintained"
- https://github.com/jamiepine/voicebox/blob/main/docs/content/docs/overview/gpu-acceleration.mdx — Intel Arc XPU/IPEX, A- og B-serien
- https://openbmb.cn/en/blog/voxcpm-2-hugging-face-trending-top-2
- https://voxcpm.readthedocs.io/en/latest/
- https://github.com/OpenBMB/VoxCPM
- https://github.com/Zyphra/ZONOS3-Mini
- https://www.zyphra.com/our-work/zonos3-mini
- https://github.com/fishaudio/fish-speech
- https://github.com/QwenLM/Qwen3-TTS
- https://github.com/FunAudioLLM/CosyVoice
- https://github.com/index-tts/index-tts
- https://github.com/hexgrad/kokoro
- https://github.com/kyutai-labs/delayed-streams-modeling
- https://github.com/rhasspy/piper

**Gated / ikke verifisert (HTTP 401):**
- https://huggingface.co/kyutai/pocket-tts
- https://huggingface.co/sesame/csm-1b

**Tekniske rapporter (referert i model cards):**
- VoxCPM2: arXiv 2509.24650 (VoxCPM v1); VoxCPM2 siteres som "VoxCPM Team, GitHub, 2026"
- Fish S2: arXiv 2603.08823
- Fish Drama 3: arXiv 2610.18010
- VibeVoice: arXiv 2508.19205
- Qwen3-TTS: arXiv 2601.15621
- CosyVoice3: arXiv 2505.17589
- IndexTTS-2.5: arXiv 2601.03888
- ZONOS3-Mini: arXiv 2611.16525
- Kyutai TTS: arXiv 2509.08753

---

*Rapporten er ren research. Ingenting er installert, ingen modellvekter er lastet ned, og ingen eksisterende installasjon på maskinen er endret. Alle kommandoer i §6 er ueksekverte hypoteser.*
