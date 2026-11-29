# 03 — Intel Arc B580: kjøretidsstack, norsk STT og norske LLM-er

**Prosjekt:** Nimay — lokal, norsk AI-assistent
**Dato:** 28. november 2026
**Forfatter:** research-agent (arc-stack-research)
**Målmaskinvare:** Intel Arc B580 (12 GB GDDR6, Battlemage / Xe2, BMG-G21), Windows 11. Sekundært: NVIDIA RTX 4080 16 GB — **kun referanse**, aldri brukt som bevis på Arc-ytelse i denne rapporten. Eksisterende Debian-server på LAN (uten GPU om ikke annet er sagt).

---

## 0. Leserveiledning, metode og merking

### 0.1 Merkekonvensjon

| Merke | Betyr | Hva som kreves |
|---|---|---|
| ✅ **Verifisert** | Bekreftet i primærkilde (offisiell dokumentasjon, kodelager, modellkort, utgivelsesnotat) **eller** reproduserbar måling fra navngitt tredjepart med oppgitt build/driver | Kilde-URL finnes i teksten |
| 🟡 **Antatt** | Sannsynlig ut fra indirekte evidens, men **ikke** bekreftet for B580 + Windows 11 + november 2026 | Må måles før det bygges på |
| ❓ **Ukjent** | Ingen kilde funnet. Vi vet at vi ikke vet | Må undersøkes eller designs rundt |

**Viktig:** «Verifisert» betyr *verifisert i kilden*, ikke «verifisert av oss på denne maskinen». Ingenting er installert eller kjørt i denne runden (jf. oppdraget: kun research). Alle ytelsestall er derfor andres målinger, gjengitt med build/driver der kilden oppgir det.

### 0.2 Kildekritikk — hva jeg har vært skeptisk til

1. **NVIDIA-tall er ikke Arc-tall.** B580 har ~456 GB/s båndbredde og 160 XMX-enheter; RTX 4080 har ~717 GB/s og helt annen compute. Ingenting fra 4080 er overført. Der en kilde bare oppgir «RTX 4090: X tok/s», er den utelatt.
2. **«Vulkan er 5× raskere enn SYCL på B580»** — denne påstanden sirkulerer på LinkedIn/aggregatorer. Den kan spores til **inferzero**, en tredjeparts llama.cpp-fork med egne Xe2-kjerner, ikke til vanilla llama.cpp. Se §A.5.3. Konklusjonen «Vulkan slår SYCL» holder **ikke** som generell sannhet.
3. **GitHub-issues er bevis på feilmoduser, ikke på fravær av funksjoner.** At noen rapporterer at AWQ feiler på B580 betyr at *den konfigurasjonen* feiler — ikke at XPU-stacken er ubrukelig.
4. **Eldre guider (2024–tidlig 2025) er delvis utdaterte.** IPEX-LLM ble arkivert i januar 2026; llama.cpp SYCL fikk Flash-Attention i mars 2026 og nye K-quant-reorder i april/mai 2026. Guider som anbefaler IPEX-LLM er nå en blindgate.
5. **Enkeltblogger er indikative, ikke normative.** `touch-sp.hateblo.jp` er en seriøs og repeterbar hobby-måler (oppgir build, oneAPI-versjon, `llama-bench`-tabeller), men er n=1 maskin. Behandlet som 🟡 der den ikke støttes av annet.

### 0.3 Kort oppsummering (detaljene i §A–§C, konklusjonene i §D)

- **Kjørbart i dag på B580:** llama.cpp **SYCL** (offisielt verifisert for B580, Windows-binærfiler finnes), llama.cpp **Vulkan** (fungerer, men tregere på generering), **OpenVINO GenAI** (Intel-native, bra for STT/TTS), **SGLang XPU** (3 modeller verifisert på B580, kun kildebygging), **vLLM XPU** (fungerer for Llama/Qwen2.5/Qwen3-klassen, men skjør).
- **Dødt:** **IPEX-LLM** (arkivert jan 2026), **BigDL** (arkiveres 30. juni 2026). Ikke bygg Nimay på dem.
- **Norsk STT:** **nb-whisper** er fortsatt referansen (NST: 2,2 % WER mot Whisper large-v3 sitt 6,8 %). Varianter: `large`, `large-distil-turbo-beta` (756M), `medium`, og `verbatim`-varianter. Apache-2.0. Parakeet/Canary/Kyutai/Moonshine **støtter ikke norsk** — viktig negativfunn.
- **Norsk LLM på 12 GB:** realistisk vindu er **8–12B dense i Q4/Q5**. Beste dokumenterte norske kvalitet i det vinduet: **NorMistral-11B** og **borealis-12b**; beste verktøybruk: **Qwen3.5-9B**; **Gemma 4 12B QAT** som bredt, godt dokumentert alternativ.

---

# A. Intel Arc B580 — kjøretidsstack for LLM, TTS og STT

## A.1 Maskinvareforutsetninger (satt, ikke antatt)

| Egenskap | Verdi | Merking |
|---|---|---|
| GPU | Arc B580, BMG-G21, Xe2 «Battlemage», 20 Xe-kjerner, 160 XMX-enheter | ✅ (Intel ARK, [spec](https://www.intel.com/content/www/us/en/products/sku/241598/intel-arc-b580-graphics/specifications.html)) |
| VRAM | 12 GB GDDR6, 192-bit, **456 GB/s** | ✅ (ARK) |
| Buss | PCIe 4.0 **x8** (ikke x16) | ✅ (ARK) — viktig for «host fallback»-scenarier, se §A.9 |
| XMX | DPAS, 16-lane sub-grupper på diskrete Xe2-kort | ✅ (bekreftet indirekte av [inferzero xe2-tuning](https://github.com/rizagp/inferzero/blob/main/docs/xe2-tuning.md) og [arXiv 2605.29752](https://arxiv.org/abs/2605.29752)) |
| Driverversjon | Windows: Intel Arc-driver 32.0.101.x-serien; Linux: `intel-compute-runtime` 26.4x + IGC | 🟡 (versjonsnumre endres; se §A.9) |

**Båndbredde er den harde skranken.** For en modell med *B* GB vekter er teoretisk tak for generering ≈ 456 / *B* tok/s. Det gir:

| Modellstørrelse | Q4_K_M-størrelse | Teoretisk tak | Realistisk på B580 (målt) |
|---|---:|---:|---:|
| 4B | ~2,6 GB | ~175 tok/s | 90–95 tok/s (inferzero-fork), ~? vanilla |
| 8B | ~4,7 GB | ~97 tok/s | **53 tok/s** (SYCL, målt) |
| 12B | ~7,0 GB | ~65 tok/s | ~35–40 tok/s (antatt) |
| 20B MoE (gpt-oss) | ~12–13 GB | ~36 tok/s | 18,6 tok/s ved delvis offload (målt) |
| 27B IQ3_S | ~11,3 GB | ~40 tok/s | 3,5–13,7 tok/s (host-offload, målt) |

Kilde for målt 8B/20B: [touch-sp, feb. 2026](https://touch-sp.hateblo.jp/entry/2026/02/22/183744). Kilde for 27B: [inferzero xe2-tuning §ARC_HOST_CPU](https://github.com/rizagp/inferzero/blob/main/docs/xe2-tuning.md). **Denne tabellen er det viktigste sanity-verktøyet du har** — se §A.10.

---

## A.2 Status per stack, november 2026

| Stack | Status | B580-evidens | Merking |
|---|---|---|---|
| **llama.cpp SYCL** (`ggml-sycl`) | **Aktiv, primær Intel-vei.** Flash-Attn (2026-03), K-quant-reorder + fused MoE (2026-04/05), oneAPI 2025.3.3 | «Intel Arc B-Series / Support / **Arc B580**» i verifisert enhetstabell; Windows 11 støttet med ferdig binærpakke | ✅ |
| **llama.cpp Vulkan** (`ggml-vulkan`) | Aktiv, fungerer på Arc, men taper på generering i nyere målinger | Målt på B580: 27,2 tok/s (8B) og 16,8 tok/s (35B MoE) | ✅ (målt), 🟡 (generelt) |
| **PyTorch XPU** (`torch==2.9/2.10+xpu`) | Aktiv, offisiell Intel-wheel | Brukt i SGLang- og vLLM-oppsett på B580 | ✅ |
| **vLLM XPU** | Aktiv, men skjør på nye arkitekturer | Issue #36350: Qwen3.5 krasjer på B580; #41469: AWQ feiler | ✅ (at det kjører) / 🟡 (stabilitet) |
| **SGLang XPU** | Aktiv, «optimalisert for Arc B- og Pro B-serien» | **3 modeller verifisert på B580** (BF16): Llama-3.2-3B, Llama-3.1-8B, Qwen2.5-1.5B | ✅ |
| **OpenVINO / OpenVINO GenAI** | Aktiv, Intel-native, moden for CV/STT/TTS/LLM | Ingen B580-spesifikk måling funnet; GPU-plugin støtter Arc | 🟡 |
| **OpenVINO Model Server (OVMS)** | Aktiv | — | 🟡 |
| **ONNX Runtime + OpenVINO EP** | Aktiv | `onnxruntime-openvino==1.24.1` + `openvino==2025.4.1` brukt i Arc-TTS-prosjekt | ✅ (finnes) / 🟡 (ytelse) |
| **ONNX Runtime + DirectML EP** | Aktiv, men DML er ikke Intel-optimalisert for XMX | — | 🟡 |
| **Optimum-Intel** | Aktiv (transformers → OpenVINO IR) | — | 🟡 |
| **OpenArc** (OpenVINO-basert server) | Aktivt tredjepartsprosjekt: LLM, VLM, **Whisper**, **Kokoro-TTS**, **Qwen3-ASR/TTS**, embeddings | Oppgir Intel-device-støtte via OpenVINO | 🟡 |
| **Triton XPU** (`pytorch-triton-xpu` 3.5/3.6) | Aktiv, følger torch | Brukt av vLLM/SGLang XPU | ✅ |
| **IPEX-LLM** | **ARKIVERT januar 2026** — ikke vedlikeholdt | — | ✅ ([Phoronix](https://www.phoronix.com/news/Intel-Ending-BigDL)) |
| **BigDL** | **Arkiveres 30. juni 2026** | — | ✅ ([Phoronix](https://www.phoronix.com/news/Intel-Ending-BigDL)) |
| **Ollama (Vulkan)** | Fungerer på Arc, men uklar akselerasjonsstatus i UI | Issue #19301: kjører på Arc iGPU via Vulkan, men appen varsler ikke når akselerasjon er av | 🟡 |
| **LM Studio (Vulkan)** | Fungerer dårlig/ustabilt på Arc historisk | «Error surveying hardware», 0 GPU-er på A770; «ikke stol på LM Studio for GPU på Arc» | 🟡/❌ |
| **KoboldCpp (Vulkan)** | Skal fungere via Vulkan | Ingen B580-måling funnet | ❓ |

---

## A.3 PyTorch 2.x med XPU — versjoner og operatørbegrensninger

### A.3.1 Versjoner i omløp (november 2026)

| Komponent | Versjon sett i bruk | Kilde | Merking |
|---|---|---|---|
| `torch` | **2.9.0+xpu** | SGLang XPU-installasjonskommando | ✅ |
| `torch` | **2.10.0+xpu** | vLLM-issue #36350 (B580, mars 2026) | ✅ |
| `pytorch-triton-xpu` | **3.5.0** / **3.6.0** | SGLang / vLLM-issue | ✅ |
| `torchvision` / `torchaudio` | 0.25.0+xpu / 2.10.0+xpu | vLLM-issue | ✅ |
| oneAPI-kompilator | **2026.1.0** (DPC++), 2025.3.3 | touch-sp sep. 2026 / llama.cpp SYCL-nyheter | ✅ |

Installasjonskanal: `--index-url https://download.pytorch.org/whl/xpu`. SGLang-dokumentasjonen advarer eksplisitt mot å la pip hente CUDA-varianten: *«Set PyTorch XPU as primary pip install channel to avoid installing the larger CUDA-enabled version and prevent potential runtime issues.»*

### A.3.2 Kjente operatør-/funksjonsbegrensninger (verifiserte feilmoduser)

| Begrensning | Konsekvens | Kilde | Merking |
|---|---|---|---|
| **`XPU Graph is not supported in the current PyTorch version`** | Ingen CUDA-graph-ekvivalent → høyere CPU-overhead per token, dårligere lav-latens | vLLM advarer ved oppstart på B580 | ✅ |
| **Kun `NHD` KV-cache-layout** | `VLLM_KV_CACHE_LAYOUT` tvinges til NHD; andre layouts ikke støttet av XPU-attention-kjernene | vLLM xpu.py | ✅ |
| **AWQ-dequantisering mangler** (`_C` mangler `awq_dequantize`) | AWQ-kvantiserte modeller feiler på XPU | [vllm#41469](https://github.com/vllm-project/vllm/issues/41469) | ✅ |
| **DeltaNet/GDN-arkitekturer** (Qwen3.5 «next»-familie) kaller `torch.cuda` internt via FLA-ops | Krasj: `RuntimeError: PyTorch was compiled without CUDA support` | [vllm#36350](https://github.com/vllm-project/vllm/issues/36350) | ✅ |
| **Ingen `split-mode: row`** i llama.cpp SYCL | Kun `none`/`layer` for multi-GPU | llama.cpp SYCL-doc | ✅ |
| **Ingen AOT-kompilering** i llama.cpp SYCL | Treg første oppstart (JIT), normal ytelse etterpå | llama.cpp SYCL-doc | ✅ |
| **Flash-Attention i SYCL** er ny (2026-03) og «performance impact depends on LLM» | Må måles per modell; kan gi lavere minnebruk | llama.cpp SYCL-nyheter | ✅ |

**Praktisk konsekvens for Nimay:** på XPU må du regne med **BF16 eller FP16 vekter**, ikke int4-AWQ/GPTQ. Det betyr at 8B-modeller i BF16 (≈16 GB) **ikke** får plass i 12 GB. XPU-veien er derfor i praksis forbeholdt (a) modeller ≤ 3B i BF16, eller (b) FP8/INT8-varianter der de finnes, eller (c) servering på en maskin med mer VRAM. Dette er en av de viktigste arkitekturkonklusjonene i rapporten.

---

## A.4 IPEX-LLM / intel-extension-for-pytorch — status

| Faktum | Detalj | Merking |
|---|---|---|
| IPEX-LLM arkivert | «IPEX-LLM itself is no longer maintained and was already archived back in January [2026]» | ✅ [Phoronix 13.06.2026](https://www.phoronix.com/news/Intel-Ending-BigDL) |
| BigDL arkiveres | Arkivvarsel oppdatert til **30. juni 2026** | ✅ samme kilde |
| Community-fork | `Nexenek/ipex-llm` — «Community support for ipex-llm after intel archived it», README oppdatert 15. april 2026 | ✅ [github.com/Nexenek/ipex-llm](https://github.com/Nexenek/ipex-llm) |
| Historisk funksjonalitet | XPU-akselerasjon for Ollama, llama.cpp, PyTorch, HF; Arc B580 nevnt eksplisitt i prosjektets demo-liste | ✅ (men historisk) |
| IPEX (ikke-LLM) | `intel-extension-for-pytorch` lever videre som separat prosjekt med XPU-støtte | 🟡 |

**Anbefaling:** ikke bruk IPEX-LLM som fundament. Den er arkivert av Intel, forken er en enkeltvedlikeholder, og både llama.cpp SYCL og OpenVINO dekker behovet bedre i 2026. Risikoen er at Nimay låser seg til et dødt API.

---

## A.5 llama.cpp: SYCL vs Vulkan på B580

### A.5.1 SYCL — offisielt verifisert for B580

Fra llama.cpp sin egen SYCL-dokumentasjon ([docs/backend/SYCL.md](https://github.com/ggml-org/llama.cpp/blob/master/docs/backend/SYCL.md)):

- **Verifisert enhetstabell:** «Intel Arc B-Series | Support | **Arc B580**». ✅
- **OS:** Linux (Ubuntu 22.04, Fedora, Arch) og **Windows 11** — begge «Support». ✅
- **Windows-binær:** `llama-bXXXX-bin-win-sycl-x64.zip` inkluderer SYCL-kjøretid og DLL-er; **du trenger ikke installere oneAPI** for å bruke den. ✅
- **Verifisert utgivelse:** build **b5377** (2025-05-15) er merket «Arc B580/Linux/oneAPI 2025.1» + «LNL Arc GPU/Windows 11/oneAPI 2025.1.1». Merk: B580-verifiseringen er på **Linux**; Windows-verifiseringen er på Lunar Lake-iGPU. 🟡 for B580+Windows-kombinasjonen spesifikt.
- **Nyheter 2026:** Flash-Attention (03), K-quant-reorder for Q4_K/Q5_K/Q6_K/Q8_0 + fused MoE (04–05), oneAPI 2025.3.3-bygg.
- **Fjernet:** Nvidia/AMD-støtte i SYCL-backenden (2026-02) fordi oneAPI-pluginen forsvant.

**Kvantiseringer som fungerer (verifisert):** K-quants (`Q4_K_M`, `Q5_K_M`, `Q6_K`), `Q8_0`, og IQ-typene `IQ4_NL`, `IQ4_XS`, `IQ3_XXS`, `IQ3_S`, `IQ2_XXS`, `IQ2_XS`, `IQ2_S`, `IQ1_S`, `IQ1_M` (IQ-støtte siden 2024.4). I tillegg er `MXFP4`-MoE nylig optimalisert i SYCL-backenden (se §A.5.4). ✅

**Kritiske miljøvariabler** (fra samme doc):

| Variabel | Standard | Betydning for Nimay |
|---|---|---|
| `GGML_SYCL_DEBUG=1` | 0 | Slår på SYCL-logging — **dette er hvordan du ser om kjerner faktisk går på GPU** |
| `GGML_SYCL_HOST_MEM_FALLBACK` | ON | **Tillater at inferens fortsetter i redusert hastighet (lesing over PCIe) i stedet for å feile når VRAM er full.** Dette er den viktigste kilden til «stille» ytelsestap |
| `GGML_SYCL_F16=ON/OFF` | OFF | FP16-bygg; «different accuracy and performance on LLMs» |
| `GGML_SYCL_ENABLE_FLASH_ATTN=1` | 1 | Lavere minnebruk |
| `GGML_SYCL_ENABLE_LEVEL_ZERO=1` | 1 | Lavere system-RAM-bruk på Intel dGPU |
| `ZES_ENABLE_SYSMAN=1` | 0 | **Nødvendig for at llama.cpp skal se ledig GPU-minne** ved `--split-mode layer` |
| `GGML_SYCL_DISABLE_GRAPH=1` | 1 | SYCL Graph er av som standard («no better performance») |

### A.5.2 Vulkan — fungerer, men taper på generering

Vulkan-backenden er portabel og krever ingen oneAPI. På B580 er den **målbar**, men:

- **Februar 2026 (B580, Linux):** 8B Q4_K_M ga Vulkan *høyere* prompt-prosessering (835,6 vs 792,1 tok/s) men **halvparten** av genereringshastigheten (27,2 vs 53,3 tok/s). For 20B MoE med `-ngl 16` var de nesten like (21,4 vs 18,6 tok/s). → [touch-sp 22.02.2026](https://touch-sp.hateblo.jp/entry/2026/02/22/183744)
- **September 2026 (B580, Linux, b10783):** 35B-A3B MoE Q4_K_M med `-ngl 20`: SYCL 438,4 / 29,86 tok/s mot Vulkan 174,4 / 16,80 tok/s. «SYCLの圧勝でした» (SYCL vant klart). → [touch-sp 03.09.2026](https://touch-sp.hateblo.jp/entry/2026/09/03/205841)

**Tolkning:** Vulkan er et greit *fallback* og en nyttig *kontrollmåling* (hvis Vulkan og SYCL gir samme hastighet, er sannsynligvis ingen av dem akselerert ordentlig). Men for produksjon på B580 er SYCL førstevalget.

### A.5.3 «Vulkan 5× raskere» — påstanden og dens opphav

En LinkedIn-post (TheNextGenTechInsider) hevder B580 gir «opptil 3870 tokens per sekund» og at Vulkan slår SYCL «med over 5×» for Qwen3.5. 🟡

Sporet tilbake: tallene ser ut til å komme fra **inferzero**, en tredjeparts llama.cpp-fork med håndskrevne Xe2-kjerner (`gemm_xw.cl`, H8-rotasjon, MTP-drafting). Forkens egen dokumentasjon oppgir for Qwen3.5-4B Q4_K_M: **inferzero 7 915 / 92,6** mot **llama.cpp SYCL 1 520 / 95,4** og **llama.cpp Vulkan 2 411 / 79,7** (pp512/tg128). 🟡 ([inferzero docs](https://github.com/rizagp/inferzero/blob/main/docs/xe2-tuning.md))

Altså: 5×-påstanden gjelder **en fork mot vanilla SYCL**, ikke Vulkan mot SYCL. Vanilla Vulkan er ~1,6× raskere enn vanilla SYCL på *prompt*, og ~0,8× på *generering* i samme måling. **Ikke bruk «Vulkan 5×» som grunnlag for backend-valg.** ❌

### A.5.4 SYCL og MXFP4-MoE (relevant for gpt-oss)

llama.cpp-SYCL fikk i build ~b11540 optimalisert MXFP4-MoE med «expert weight reorder». Rapportert måling (Windows 11, oneAPI 2026.0, **Arc Pro B70**): gpt-oss-20b dekode **55,84 → 106,64 tok/s** enkeltkort; gpt-oss-120b dobbeltkort 33,27 → 67,14 tok/s. 🟡 ([aggregert kilde](https://www.shaqiu.cn/tracking/engineering%3Allama-sycl-mxfp4-b11540))

Merk: Pro B70 har mer VRAM enn B580, så 20B-modellen får plass der og ikke her. På B580 må gpt-oss-20b delvis offloades → forvent **17–22 tok/s**, ikke 106.

### A.5.5 Benchmark-tabell for B580 (alle tall er Arc-målinger, ikke NVIDIA)

| Dato | Modell | Kvant | Backend | ngl | pp512 (tok/s) | tg128 (tok/s) | Kilde | Merking |
|---|---|---|---|---:|---:|---:|---|---|
| 2026-02 | Qwen3-8B (Swallow) | Q4_K_M | SYCL | 99 | 792,1 | **53,3** | [touch-sp](https://touch-sp.hateblo.jp/entry/2026/02/22/183744) | ✅ |
| 2026-02 | Qwen3-8B (Swallow) | Q4_K_M | Vulkan | 99 | 835,6 | 27,2 | samme | ✅ |
| 2026-02 | GPT-OSS-20B | Q4_K_M | SYCL | 16 | 411,7 | 18,6 | samme | ✅ |
| 2026-02 | GPT-OSS-20B | Q4_K_M | Vulkan | 16 | 293,3 | 21,4 | samme | ✅ |
| 2026-09 | Ornith-1.5-35B-A3B (MoE) | Q4_K_M | SYCL | 20 | 438,4 | 29,9 | [touch-sp](https://touch-sp.hateblo.jp/entry/2026/09/03/205841) | ✅ |
| 2026-09 | Ornith-1.5-35B-A3B (MoE) | Q4_K_M | Vulkan | 20 | 174,4 | 16,8 | samme | ✅ |
| 2026-11 | Qwen3.8-27B | IQ3_S | SYCL-fork (inferzero) | auto | 1 783–1 890 | 3,5–13,7 | [inferzero](https://github.com/rizagp/inferzero/blob/main/docs/xe2-tuning.md) | 🟡 |
| 2026-11 | Samme 27B | IQ3_S | **llama.cpp SYCL** (til sammenligning) | delvis | — | 11,4 | samme («llama.cpp, which runs the layers it cannot fit on the CPU, 11.4 tok/s») | 🟡 |
| 2026-? | 27B, 1-bit «PTQ1_0» | PTQ1_0 | SYCL, **Windows 11** | — | 1 559,7 | 45,9 | [Bonsai community-bench](https://atomgit.com/GitHub_Trending/bo/Bonsai-demo/blob/main/community-benchmarks/bonsai2/sycl-arc-b580-12gb-windows.md) | 🟡 (uvanlig kvant, ukjent kvalitet) |

**Fravær av tall er også informasjon:** jeg fant **ingen** uavhengig, repeterbar B580-måling for vLLM XPU eller SGLang XPU (throughput/latency). Det finnes konfigurasjonslogger (se §A.7) men ikke ytelsestall. ❓

---

## A.6 vLLM XPU — hva som faktisk skjer på B580

Konfigurasjonen under er hentet fra en ekte B580-kjøring (2× B580, Ubuntu 24.04, torch 2.10.0+xpu, triton-xpu 3.6.0, vLLM `0.1.dev14581`, mars 2026) — [vllm#36350](https://github.com/vllm-project/vllm/issues/36350):

| Observasjon fra loggen | Betydning | Merking |
|---|---|---|
| `Setting VLLM_KV_CACHE_LAYOUT to 'NHD' for XPU` | Kun NHD støttet | ✅ |
| `XPU Graph is not supported ... disabling cudagraph_mode` | Ingen graph-optimalisering | ✅ |
| `Using Triton backend` (attention) | Attention går via Triton-XPU | ✅ |
| `Available KV cache memory: 4.38 GiB` → `GPU KV cache size: 71,280 tokens` → `Maximum concurrency for 16,384 tokens per request: 15.51x` | **Continuous batching + paged KV fungerer på XPU.** 71k tokens KV på 2 kort med 4B BF16-modell | ✅ |
| `--max-num-seqs 8`, `-tp 2` over PCIe (XCCL, `CCL_ATL_TRANSPORT=ofi`) | Tensor-parallellisme fungerer, men over PCIe → merkbar all-reduce-kostnad | ✅ |
| Krasj på første request for Qwen3.5 (GDN/DeltaNet-ops kaller `torch.cuda`) | Qwen3.5-familien var ikke støttet i mars 2026 | ✅ |

**Implikasjon:** vLLM XPU er den eneste veien jeg har *bevis* for at paged KV-cache + continuous batching kjører på B580. Men den er (a) avhengig av BF16, (b) skjør for nye modellarkitekturer, (c) uten graph-optimalisering. For Nimay på 12 GB er BF16-kravet diskvalifiserende for 8B+ — med mindre man aksepterer 3B-klassen.

**AWQ-feil på B580:** [vllm#41469](https://github.com/vllm-project/vllm/issues/41469) — `AttributeError: '_C' object has no attribute 'awq_dequantize'` ved kjøring av `gemma-4-E4B-it-AWQ-4bit` på XPU. Bekrefter at int4-AWQ ikke er en farbar vei på XPU i 2026. ✅

---

## A.7 SGLang XPU — den mest «verifiserte» serveringsveien

Fra [SGLang XPU-dokumentasjonen](https://docs.sglang.de/platforms/xpu.html) (sist oppdatert 30. desember 2025):

- **«SGLang er optimalisert for Intel Arc Pro B-serie og Intel Arc B-serie.»** ✅
- **Optimert modelliste, verifisert på Arc B580:** `meta-llama/Llama-3.2-3B-Instruct`, `meta-llama/Llama-3.1-8B-Instruct`, `Qwen/Qwen2.5-1.5B` — **kun BF16**. ✅
- Installasjon: **kun fra kilde** (`pyproject_xpu.toml`), Docker «i aktiv utvikling». ✅
- Spesifikk XPU-attention-backend: `--attention-backend intel_xpu`, `--page-size` ∈ {32, 64, 128}, `--disable-overlap-schedule` påkrevd. ✅
- Avhengigheter: `torch==2.9.0+xpu`, `torchao`, `pytorch-triton-xpu==3.5.0`, `xgrammar --no-deps` (fordi xgrammar drar inn CUDA-triton). ✅

**Merk:** `xgrammar` er strukturert-generering-backenden. At SGLang-XPU bevisst installerer den uten avhengigheter betyr at **strukturert output / JSON-schema er tilgjengelig på XPU** — relevant for Nimays verktøykall (§C.3). ✅ (at det er installert) / 🟡 (at det fungerer feilfritt på B580).

**Domen: 3 modeller, BF16, kildebygging.** Det er tynt, men det er den eneste serveringsstacken der noen har skrevet «verifisert på Arc B580» i offisiell dokumentasjon.

---

## A.8 OpenVINO, ONNX Runtime, Optimum-Intel, OpenArc

### A.8.1 OpenVINO GenAI

- OpenVINO er Intels egen inferens-runtime med GPU-plugin for Arc (Xe/Xe2). Modeller konverteres til IR via `optimum-intel` eller `ovc`.
- **Ingen B580-spesifikk LLM-måling funnet.** 🟡
- **Men:** det finnes konkrete, navngitte Arc-bygg for tale:
  - `josteinbe/nb-whisper-medium-ov-int8` — «OpenVINO IR + INT8 weight-quantized build of NbAiLab/nb-whisper-medium, optimized for low-latency local inference with openvino-genai on Intel CPUs, integrated GPUs, and NPUs». ✅ ([HF-kort](https://huggingface.co/josteinbe/nb-whisper-medium-ov-int8))
  - `nicole-dsouza/kokoro-onnx` — «Kokoro ONNX – Offline AI TTS for Intel Arc GPU», pinnet `onnxruntime-openvino==1.24.1`, `openvino==2025.4.1`, `numpy==2.5.2`. ✅ ([github](https://github.com/nicole-dsouza/kokoro-onnx))
- **Vurdering:** OpenVINO er den mest sannsynlige veien til *fungerende* STT+TTS på B580 i dag, fordi (a) modellene er små, (b) INT8 er støttet og kvalitetssikret, (c) det finnes ferdige Arc-bygg å sammenligne med.

### A.8.2 ONNX Runtime

| EP | Bruk på Arc | Merking |
|---|---|---|
| **OpenVINO EP** | Anbefalt for Intel GPU. Brukes av kokoro-onnx-Arc-bygget | ✅ (finnes) / 🟡 (ytelse) |
| **DirectML EP** | Fungerer, men DML er en generisk DirectX-vei uten XMX-bevistthet. Forvent lavere ytelse enn OpenVINO/SYCL | 🟡 |
| **CPU EP** | Referanse — **dette er «fallback» du skal oppdage** | ✅ |

`onnxruntime-genai` med OpenVINO/DML er dokumentert støttet for Intel Arc GPU (se [`INTEL_NPU_GUIDE.md`](https://huggingface.co/onnx-community/WebWorld-8B-Onnx/blob/main/INTEL_NPU_GUIDE.md), hvor Arc GPU listes som «Provider: OpenVINO/DML — Support: Yes»). ✅

### A.8.3 OpenArc

OpenArc (`SearchSavior/OpenArc`) er en OpenVINO-basert server som eksponerer **OpenAI-kompatible endepunkter** for LLM, VLM, **Whisper**, **Kokoro-TTS**, **Qwen3-ASR/TTS**, embeddings og rerankere. 🟡 ([github](https://github.com/SearchSavior/OpenArc), [DeepWiki](https://deepwiki.com/SearchSavior/OpenArc))

Dette er interessant for Nimay fordi det er den eneste komponenten jeg fant som dekker **LLM + STT + TTS bak ett OpenAI-API på Intel-hardware**. Risiko: tredjeparts, én vedlikeholder, OpenVINO-låst.

### A.8.4 TTS på B580 — hva som finnes

| TTS | Vei til Arc | Status | Merking |
|---|---|---|---|
| **Kokoro** (82M) | ONNX + OpenVINO EP | Ferdig Arc-bygg finnes | ✅ |
| **Qwen3-TTS** | OpenVINO (OpenArc), eller AI Playground | Nevnt i begge | 🟡 |
| **Intel AI Playground** (audio-modus) | Innebygd «speech-to-text and text-to-speech presets, including voice design and custom voices»; kataloger `qwen3-tts/` og `whisper-backend/`; krever Arc A/B med ≥8 GB VRAM | ✅ (finnes) / 🟡 (norsk kvalitet) |
| **Piper** | CPU (ONNX) — ingen GPU-vei | ✅ på CPU | — |

**Norsk TTS er en åpen problemstilling.** Jeg fant **ingen** dokumentert norsk TTS av god kvalitet på Arc i kildene. ❓ Dette bør bli egen research-oppgave (NB-Språkbanken har norske stemmeressurser; Piper har `no_NO`-stemmer av varierende kvalitet).

---

## A.9 Xe2 / Battlemage-spesifikke problemer

### A.9.1 XMX og sub-grupper

- Diskrete Xe2-kort (B580, B60, B70) har **16-lane sub-grupper** med XMX/DPAS. 8-lane-varianter finnes på iGPU-er (Arc 140T) og Alchemist. ✅ ([inferzero](https://github.com/rizagp/inferzero/blob/main/docs/xe2-tuning.md))
- **f16 vektormatematikk går på FP32-hastighet i 16-lane sub-grupper** fordi `mad (16|M0):hf` bare fyller halve Xe2-registeret; bare 32-lane sub-grupper gir «packed» 2× rate. Målt på Pro B70: 21,4 av 45,9 TFLOPS f16. 🟡 (målt på B70, ikke B580 — men samme arkitektur)
- **Praktisk råd:** bruk f32/bf16 der du kan velge, og ikke forvent at `GGML_SYCL_F16=ON` gir gratis ytelse. llama.cpp-docen sier eksplisitt at FP32/FP16 må testes per modell.

### A.9.2 BF16-GEMM kan nå ~95 % av peak — men ytelsen er «taggete»

[arXiv 2605.29752](https://arxiv.org/abs/2605.29752) («From Roofline to Ruggedness», mai/juli 2026) måler **BF16 NN GEMM på Arc B580 med sycl-tla** over 32 768 konfigurasjoner:

- «Roughness» (gjennomsnittlig steg-til-steg-endring i throughput) starter på **16,8 TFLOPs per 128-stegs N-endring**, mot et ideelt 2,0.
- To-trinns optimalisering (dynamisk tile-valg + padding/splitting) kutter roughness med **70 %** og øker gjennomsnittlig throughput med **30 %**.
- Produksjonskjernen og deres optimerte stack måler begge **~95 % av peak**, men graderes til **L0 og L2** fordi roughness er langt over hardware-gulvet.

**Tolkning for Nimay:** B580 kan utnytte XMX godt (95 % av peak er mulig), men **gjennomstrømningen svinger 30 % mellom nærliggende matriseformer**. Det betyr at (a) benchmarks på én prompt-lengde ikke er representative, og (b) valg av `--batch-size`/kontekstlengde kan gi overraskende store utslag. Dette er ikke en «Intel er dårlig»-observasjon — det er en advarsel mot å tro på enkelttall.

### A.9.3 Minne: 12 GB og «host fallback»-fellen

Dette er den **viktigste** enkeltrisikoen på B580:

1. **`GGML_SYCL_HOST_MEM_FALLBACK` er ON som standard.** Når VRAM er full under «quantized weight reorder», fortsetter llama.cpp å kjøre — men leser vekter over PCIe i redusert hastighet. Du får **ingen feilmelding**, bare dårlig ytelse. ✅ (llama.cpp SYCL-doc)
2. **`ARC_HOST_KEEP_GB` / `ARC_HOST_CPU`** i inferzero-forken gjør noe lignende, men mer kontrollert: vekter som ikke får plass ligger i pinnet vertsminne og leses over PCIe. Målt på B580 12 GB / PCIe 3.0 med en 27B IQ3_S: auto 1,02 GiB i RAM → tg **3,53** tok/s; `KEEP=0.75` → **7,08**; med `ARC_HOST_CPU=1` → **13,70** tok/s. 🟡
3. **Over 4 GiB-allokeringer** krever `UR_L0_ENABLE_RELAXED_ALLOCATION_LIMITS=1` hvis Level Zero-veien ikke er aktiv. ✅
4. **Windows-deling:** iGPU-er deler system-RAM; B580 gjør det ikke, men Windows kan bruke «shared GPU memory» ved behov. Sjekk alltid `buffer_size` i lasteloggen mot 12 GB.

### A.9.4 Driver- og runtime-problemer (konkrete, verifiserte)

| Problem | Detalj | Kilde | Merking |
|---|---|---|---|
| **`xpu-smi` enumererer ikke B580** | `xpu-smi discovery -j` finner ikke kortet, mens `sycl-ls` gjør det. Bryter Intels egne eksempler (bl.a. IPEX' `collect_env.py`). Issue åpen siden feb. 2025 | [intel/xpumanager#92](https://github.com/intel/xpumanager/issues/92) | ✅ |
| **`ze-monitor` virker med cap** | `setcap "cap_dac_read_search=ep"` → `ze-monitor --device 1 --one-shot` rapporterer «Intel(R) Arc(TM) B580 Graphics, Total Memory: 12809404416» | samme issue | ✅ |
| **Kjernekompilering feiler** | B580 (8086:b080) med Level Zero 26.22 + IGC 2.36.3 + torch 2.6.0+xpu: «could not create …» selv om BMG-definisjoner finnes | [intel/compute-runtime#947](https://github.com/intel/compute-runtime/issues/947) | ✅ |
| **Compute runtime 26.40** kreves for «lean prefetch loop»-ytelse i inferzero | På Linux var det 10 % tregere uten | inferzero-doc | 🟡 |
| **SYCL host-mem-fallback krever Linux-kernel ≥6.8** | På Windows gjelder annen mekanisme | llama.cpp SYCL-doc | ✅ |

**Praktisk:** på Windows 11 er anbefalt rekkefølge (1) nyeste Intel Arc-driver, (2) ferdig SYCL-binær fra llama.cpp-releases (den bærer sin egen oneAPI-runtime), (3) `sycl-ls.exe` + `llama-ls-sycl-device.exe` for verifisering. Ikke prøv å matche en spesifikk oneAPI-versjon med mindre du bygger selv.

### A.9.5 «Fallback til CPU» — de fem måtene det skjer

| Mekanisme | Symptom | Hvordan oppdage |
|---|---|---|
| Modell lastet på CPU fordi `-ngl` ikke er satt / er for lavt | Lav tg, høy CPU | `llama.cpp`-loggen: `offloading N/M layers to GPU` |
| `torch.xpu.is_available()` er `False` etter driverbytte | PyTorch kjører på CPU uten varsel | Sjekk eksplisitt, se §A.10 |
| VRAM full → host-mem-fallback (llama.cpp) | Ingen feil, bare treg | `GGML_SYCL_DEBUG=1`, følg med på PCIe-trafikk |
| OpenVINO/ORT velger CPU-plugin | RTF > 1 for Whisper small | `openvino>=2025` logger device; sjekk `device="GPU"` |
| Vulkan-backend finner ingen Arc-enhet og faller til CPU | Fungerer, men 5–10× tregere | `vulkaninfo`, `llama.cpp`-loggen |

---

## A.10 Hvordan måle at akselerasjon faktisk skjer

### A.10.1 Verktøykjeden (Windows 11)

| Verktøy | Kommando | Hva du ser | Merking |
|---|---|---|---|
| **`sycl-ls`** | `sycl-ls.exe` (i oneAPI-prompt) | Skal vise `[ext_oneapi_level_zero:gpu:0] Intel(R) Arc(TM) B580 Graphics` | ✅ |
| **`llama-ls-sycl-device`** | `build\bin\llama-ls-sycl-device.exe` | Tabell med `Compute capability`, `Max compute units`, `Global mem size`. **B580 skal vise 160 compute units og ~12,8 GB** | ✅ |
| **llama.cpp oppstartslogg** | — | `detect 1 SYCL GPUs: [0] with top Max compute units:160` / `use 1 SYCL GPUs: [0] with Max compute units:160` | ✅ |
| **`GGML_SYCL_DEBUG=1`** | miljøvariabel | Detaljert SYCL-logging per operasjon | ✅ |
| **`xpu-smi`** | `xpu-smi discovery` | **Fungerer ikke på B580** (issue #92). Ikke bruk tid på det | ✅/❌ |
| **`ze-monitor` / Level Zero** | `ze-monitor --device N --one-shot` (krever `setcap` på Linux) | Total Memory, engine-bruk | ✅ (Linux) / 🟡 (Windows) |
| **Windows Task Manager → GPU** | Ytelse-fane | **Se på «Compute_0», ikke «3D».** Compute-motoren er den som skal være høy under inferens | 🟡 |
| **PresentMon / GPUView** | — | Brukstid per motor | 🟡 |
| **Intel GPA** | — | Grafikk-trace; **ikke** primærverktøy for SYCL-compute | 🟡 |
| **`torch.xpu`** | se under | Enhetsnavn, minne, egenskaper | ✅ |

### A.10.2 PyTorch-sjekk (kritisk, fordi feil er stille)

```python
import torch
print("xpu available:", torch.xpu.is_available())      # MÅ være True
print("count:", torch.xpu.device_count())
print("name:", torch.xpu.get_device_name(0))            # skal inneholde "Arc(TM) B580"
print("props:", torch.xpu.get_device_properties(0))     # total_memory ~ 12.8e9
x = torch.randn(4096, 4096, device="xpu", dtype=torch.bfloat16)
torch.xpu.synchronize()
# sanity: matmul-TFLOPS mot forventet B580-nivå (bf16 XMX: tosifret TFLOPS)
```

Hvis `is_available()` er `False`: du kjører CPU uten å få en eneste advarsel fra applikasjonen. Dette er den vanligste «stille fallback» i Python-stacken. ✅

### A.10.3 Ytelses-sanity: båndbredde-regnestykket

Dette er det billigste og mest pålitelige fallback-testen:

```
forventet_tg_tak = 456 GB/s / modell_størrelse_GB
målt_tg / forventet_tg_tak  →  bør være 0,45–0,60 for SYCL på B580
```

| Modell | Q4-størrelse | Tak | Forventet målt | Tolkning hvis du måler 8 tok/s |
|---|---:|---:|---:|---|
| 8B | 4,7 GB | 97 | 45–55 | modellen er delvis på CPU, eller `-ngl` < antall lag |
| 12B | 7,0 GB | 65 | 30–40 | som over |
| 20B MoE | 12,5 GB | 36 | 15–22 | forventet: modellen får ikke plass, delvis offload er normalt |

**Hvis målt < 25 % av taket** med full `-ngl` og modellen beviselig er i VRAM: da er det ikke «B580 er treg», det er feil backend, feil driver, eller CPU-node i grafen. ✅ (metodikk) / 🟡 (tallene)

### A.10.4 Sjekkliste før du feilsøker videre

1. `sycl-ls` viser B580 som `level_zero:gpu`. ✅/❌
2. `llama-ls-sycl-device` viser 160 compute units og ~12,8 GB. ✅/❌
3. Oppstartsloggen sier `detect 1 SYCL GPUs ... Max compute units:160`. ✅/❌
4. `ggml_sycl` står i `system_info`-blokken (backend faktisk lastet). ✅/❌
5. `buffer_size` i lasteloggen < 11 GB (ellers offload). ✅/❌
6. Task Manager viser Compute_0 > 50 % under generering. ✅/❌
7. Målt tg innenfor 45–60 % av båndbreddetaket. ✅/❌

Feiler 1–4: drivermiljø. Feiler 5–7: konfigurasjon (ngl, kontekst, kvant).

---

# B. Norsk talegjenkjenning (STT) lokalt

## B.1 Modellandskapet — hvem støtter norsk?

| Modellfamilie | Norsk? | Størrelser | Lisens | Merking |
|---|---|---|---|---|
| **NB-Whisper** (Nasjonalbiblioteket) | **Ja** — bokmål, nynorsk, engelsk | tiny 39M, base 74M, small 244M, medium 769M, **large 1550M**; + `semantic`/`verbatim`-varianter; + **`large-distil-turbo-beta` 756M** | **Apache-2.0** | ✅ ([model card](https://huggingface.co/NbAiLab/nb-whisper-large)) |
| **Whisper large-v3-turbo** (OpenAI) | Delvis — norsk er et av 99 språk, men ikke finjustert | 809M | MIT | ✅ |
| **distil-whisper** (HF) | **Nei** — engelsk-only destillasjoner | 756M / 1,5B | MIT | ✅ |
| **NVIDIA Parakeet TDT 0.6B v3** | **Nei** — 25 europeiske språk, **norsk er ikke blant dem** (bg, hr, cs, da, nl, en, et, fi, fr, de, el, hu, it, lv, lt, mt, pl, pt, ro, sk, sl, es, sv, ru, uk) | 0,6B | CC-BY-4.0 | ✅ ([model card](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3)) |
| **NVIDIA Canary** | Nei (en/es/de/fr) | 1B | CC-BY-4.0 | ✅ |
| **Microsoft VibeVoice-ASR** | **Ja** — `no` er oppført blant 50+ språk, ingen eksplisitt språkvalg, kode-veksling | ≥7B (usikker størrelse) | MIT (sjekk kortet) | ✅ (språkliste) / ❓ (norsk WER) |
| **Kyutai STT** | **Nei** — `stt-2.6b-en` (engelsk), `stt-1b-en_fr` (engelsk/fransk) | 1B / 2,6B | CC-BY-4.0 | ✅ |
| **Moonshine** (Useful Sensors) | **Nei** — engelsk | 27M–245M | MIT | ✅ |
| **SenseVoice** (Alibaba) | **Nei** — zh/yue/en/ja/ko | 234M | Apache-2.0 | ✅ |
| **Whisper (original) large-v3** | Delvis | 1,55B | MIT | ✅ |

**Hovedfunn:** utenfor Whisper-familien er det **nesten ingenting** som støtter norsk i 2026. Parakeet — som er den mest omtalte «whisper-killer» — støtter det **ikke**. Det gjør nb-whisper til et nesten selvsagt førstevalg, og det gjør «hvilken Whisper-variant» til det egentlige spørsmålet.

## B.2 Norske WER-tall (det vi faktisk har)

| Modell | Testsett | WER | Kilde | Merking |
|---|---|---:|---|---|
| **NB-Whisper Large** | NST (lest bokmål) | **2,2 %** | arXiv 2402.01917, gjengitt i [YPAI-tabell](https://ypai.ai/blog/data-engineering/european-dialect-asr-benchmark/) | ✅ |
| Whisper large-v3 | NST (lest bokmål) | 6,8 % | samme | ✅ |
| **NB-Whisper Large** | FLEURS nb_no | **5,62 %** | [hex PR #1173](https://github.com/anomalyco/hex/pull/1173) (Q8_0 GGUF) | 🟡 |
| NB-Whisper Large Distil Turbo (beta) | FLEURS nb_no | 8,65 % (1,07× turbo-hastighet) | samme | 🟡 |
| Whisper large-v3-turbo | FLEURS nb_no | 8,94 % | samme | 🟡 |
| **NB-Whisper Large Verbatim** | Dialekt/hverdagstale | **11,89 %** | [YPAI](https://ypai.ai/blog/data-engineering/european-dialect-asr-benchmark/), sitert i Språkstatus 2025 | 🟡 |
| Whisper Large | Dialekt/hverdagstale | 30,17 % | samme | 🟡 |
| Parakeet TDT 0.6B v3 | FLEURS (nordisk referanse: da 18,41 %, sv 15,08 %) | — (norsk ikke støttet) | model card | ✅ |
| VibeVoice-ASR | — | ❓ | — | ❓ |

**Les dette riktig:**
- NST-tallet (2,2 % vs 6,8 %) er **lest,标准isert bokmål** — det er den enkleste betingelsen, og forskjellen er likevel 3×.
- Dialekt-tallene (11,89 % vs 30,17 %) er mer representative for en ekte assistent. Fortsatt ~2,5× bedre.
- FLEURS-tallene er nesten like mellom nb-whisper-large (5,62 %) og distil-turbo (8,65 %). **Merk at distil-turbo er 756M mot 1550M** — halv størrelse, 1,07× hastighet, men ~3 prosentpoeng dårligere på FLEURS. Det er en reell avveining, ikke et gratis valg.

## B.3 Hvilke nb-whisper-varianter finnes

| Variant | Parametre | Merknad | Merking |
|---|---|---|---|
| `nb-whisper-tiny` … `-large` | 39M–1550M | Hovedserien. Trente i 250 000 steg på 8M klipp / 66 000 timer | ✅ |
| `nb-whisper-*-semantic` | samme | «semantic»-variant (mer meningsbasert) | ✅ |
| `nb-whisper-*-verbatim` | samme | Lavere kasus, mer ordrett — **anbefalt der tall/datoer må bevares** | ✅ |
| `nb-whisper-large-distil-turbo-beta` | **756M** | «work in progress … only for testing purposes». Kun bokmål | ✅ |

**Viktig nyansering fra modellkortet:** nb-whisper «er designet for å konvertere talespråk til grammatisk korrekte skriftlige setninger», ikke ord-for-ord. Det betyr at modellen **normaliserer** — og kan dermed også *endre* tall, datoer og egennavn. For Nimay, som skal utføre handlinger på bakgrunn av det brukeren sier, er dette en reell risiko. `verbatim`-varianten er motmiddelet. ✅

## B.4 Streaming STT

| Løsning | Norsk? | Hvordan | Merking |
|---|---|---|---|
| **whisper.cpp `whisper-stream`** | Ja, via nb-whisper GGML | NB publiserer `ggml-model.bin` og `ggml-model-q5_0.bin` for whisper.cpp | ✅ |
| **WhisperLiveKit** | **Ja** — 99+ språk inkl. norsk og nynorsk | Serverer Whisper-modeller med VAD; brukt av AssemblyAI-docen som «Whisper streaming» | ✅ ([doc](https://assemblyai.docs.buildwithfern.com/docs/streaming/whisper-streaming)) |
| **RealtimeSTT** | Ja, via faster-whisper + Silero VAD | Python, enkel å integrere | 🟡 |
| **sherpa-onnx** | Delvis — støtter Whisper-modeller, men norsk er ikke en førsteklasses streaming-modell der | ONNX, CPU/GPU | 🟡 |
| **FunASR** | **Nei** (kinesisk-fokusert) | — | ❌ |
| **Kyutai delayed-streams** | **Nei** (en/fr) | — | ❌ |
| **faster-whisper (CTranslate2)** | Ja | **CPU-only på Intel** (ingen XPU-backend); bra referanse | ✅ |

**Anbefaling:** start med **whisper.cpp + nb-whisper GGML** for både fil- og strømmetranskripsjon. Det gir (a) samme modellvekter som HF-versjonen, (b) Vulkan-backend som fungerer på B580 i dag, (c) `whisper-stream`-modus for sanntid. Gå til OpenVINO først når du trenger lavere latens.

## B.5 VAD (Voice Activity Detection)

| VAD | Versjon (nov. 2026) | Størrelse | Merknad | Merking |
|---|---|---|---|---|
| **Silero VAD** | **v6.2.3** (23. sep. 2026) | ~2 MB | v6.0 (aug. 2025): ~16 % færre feil på støyende audio, 11 % på Multi-Domain; konfigurerbar tidsoppløsning for sekund-tidsstempler. v6.2.2: offline ONNX-sekvensmodell, 16 kHz, slipper GIL. v6.2.3: torchaudio fjernet fra påkrevd installasjon | ✅ ([oversikt](https://www.cekura.ai/blogs/what-is-silero-vad)) |
| **TEN VAD** | aktiv | liten | Rask, men jeg fant ingen norsk-spesifikk evaluering | 🟡 |
| **WebRTC VAD** | gammel | ~100 kB | Fungerer, men grov og støyfølsom. Kun som nødhavn | ✅ |

**Anbefaling:** Silero VAD v6.2.x i ONNX-form. Den er språkagnostisk (trent på 6000+ språk), 2 MB, og har dokumentert forbedring på nettopp det som er vanskeligst i norsk hverdagstale: støy og lav kvalitet.

## B.6 Norsk normalisering av tall og datoer

Dette er undervurdert og bør ikke overlates til STT-modellen.

| Komponent | Status | Merking |
|---|---|---|
| **`num2words` med `lang='no'`** | Støtter norsk: `num2words('92', lang='no')`, ordinaler (`'femte'`, `'5.'`), valuta | ✅ ([PR #484](https://github.com/savoirfairelinux/num2words/pull/484)) |
| **nb-whisper sin egen normalisering** | Modellen skriver «grammatisk korrekte setninger» — den kan alt ha normalisert tall, men uten garanti | 🟡 |
| **Regelbasert norsk normalisering** | Nødvendig for datoformat (`28.11.2026` → «tjueåttende november tjuetusenogtjueseks»), klokketid, org.nr., postnummer, beløp med `kr` | 🟡 (må bygges) |
| **Språkbanken-ressurser** | Norske ressurser for tekstnormalisering finnes, men jeg har ikke verifisert en konkret pakke med API | ❓ |

**Anbefaling:** bygg en liten, testbar normaliseringsmodul med eksplisitte regler + `num2words`, og **test den mot verbatim-transkripsjoner**. Ikke stol på at STT-en gjør det riktig — en assistent som hører «tjueåttende» og skriver «28.» er greit, men en som hører «28.» og skriver «tjueåtte» og deretter tolker det som 20+8 i en dato, er en feilkilde.

## B.7 STT-konklusjon (detaljert i §D.2)

Test **fire** modeller, ikke ti: `nb-whisper-large` (referanse), `nb-whisper-large-verbatim` (tall/datoer), `nb-whisper-large-distil-turbo-beta` (latens), `nb-whisper-medium` (CPU/Edge-fallback). Bruk `large-v3-turbo` som ekstern benchmark, ikke som kandidat.

---

# C. Lokale norske LLM-er med verktøybruk på 12 GB VRAM

## C.1 Hva som får plass — regnestykket først

12 GB VRAM minus ~0,5–1,0 GB driver/kontekst/overhead gir **~11 GB til vekter + KV-cache**.

| Størrelse | Q4_K_M | Q5_K_M | Q8_0 | BF16 | Plass på B580? |
|---|---:|---:|---:|---:|---|
| 4B | 2,6 GB | 3,1 GB | 4,3 GB | 8 GB | ✅ alle |
| 8B | 4,7 GB | 5,7 GB | 8,5 GB | 16 GB | ✅ Q4/Q5, ⚠️ Q8, ❌ BF16 |
| 9B | 5,5 GB | 6,6 GB | 9,5 GB | 18 GB | ✅ Q4/Q5, ❌ BF16 |
| 12B | 7,0 GB | 8,5 GB | 12,7 GB | 24 GB | ✅ Q4/Q5 |
| 14B | 8,5 GB | 10,5 GB | 14,8 GB | 28 GB | ✅ Q4, ⚠️ Q5 |
| 20B MoE (3–4B active) | 12–13 GB | — | — | — | ⚠️ delvis offload |
| 27–31B | 16–19 GB | — | — | — | ❌ (kun med host-offload) |
| 70B | 40+ GB | — | — | — | ❌ |

**KV-cache:** for en typisk 8B med GQA (32 lag, 8 KV-hoder, head_dim 128) er det ~128 KiB/token i FP16, ~64 KiB i Q8. 4 brukere × 4k kontekst = 16k tokens ≈ **2 GB FP16** eller **1 GB Q8**. Det er levelig, men det spiser av modellbudsjettet — se §C.4.

## C.2 Norsk benchmark-evidens (med tall)

### C.2.1 Borealis-auditen (SimulaMet, mai + august 2026)

Den mest relevante norske evalueringen jeg fant for 2026: **36 norske scenarier + 155 BullshitBench-scenarier**, dommer `Qwen3.6-27B`, 10 kjøringer per modell. ([rapport](https://sushantgautam.github.io/links/borealis-audit-august-2026.html))

| Modell | Størrelse | NOR-snitt | Pass-rate | Språk | Sikkerhet | Helse | Off. sektor | BS-snitt |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| GPT-5 Mini (n=1, referanse) | — | **92,7** | 91,2 % | — | — | — | 100,0 | 45,7 |
| **Gemma 4 26B-A4B-it** (base) | 26B/A4B | **89,3** | 83,3 % | 80,6 | — | 96,8 | — | 39,3 |
| NbAiLab Gemma 4 E3 | 26B/A4B | 68,8 | 54,4 % | 46,6 | 85,0 | 79,5 | 62,8 | 45,4 |
| **borealis-27b** | 27B | 65,7 | 51,1 % | 60,3 | — | 78,5 | 53,5 | 24,1 |
| GPT-4 (n=1) | — | 64,6 | 47,2 % | — | — | — | — | 31,9 |
| GPT-3.5 Turbo (n=1) | — | 59,7 | 44,4 % | — | — | — | — | 21,6 |
| borealis-4b | 4B | — | — | — | **38,1** | 39,0 | — | — |
| borealis-1b | 1B | — | — | — | **0 %** | — | — | — |

**Tre funn som betyr noe for Nimay:**

1. **«Sikkerhet kollapser under 12B»** — forfatterne konkluderer: «Minimum viable threshold for safety-sensitive Norwegian deployment is **12b**». 4B får 38,1 på sikkerhet, 1B får 0 % pass. ✅
2. **Offentlig sektor er det svakeste domenet:** borealis-27b får **53,5** mot GPT-5 Mini-referansens **100,0** — et 46-punkters gap på NAV/Skatteetaten/UDI/Lånekassen/BankID-scenarier. For en norsk assistent som skal hjelpe med faktiske norske tjenester er dette **den viktigste svakheten**. ✅
3. **Finjustering for norsk kan skade flyt:** `gemma-3-27b-it` skårer 62,8 på språk mot borealis-27b sine 60,3 — «the base model handles Norwegian grammar better — fine-tuning degraded surface language quality». ✅

### C.2.2 NorEval-baserte tall (NorMistral-11B, generativ NorEval)

Fra [NorMistral-11B-thinking modellkort](https://huggingface.co/norallm/normistral-11b-thinking-gguf):

| Modell | NoReC_bin | NoReC_ter | NorIdiom_NB | NorIdiom_NN | NorCSQA_NB | NorCSQA_NN | NorOBQA_NB | NRK_NB | NorRewrite | NorSumm |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **NorMistral-11B*** | **86,3** | 65,2 | **55,7** | **27,7** | 70,7 | 64,2 | 83,0 | 58,8 | 51,9 | 54,3 |
| Qwen3-15B* | 83,5 | **69,6** | 22,1 | 13,2 | **83,8** | 71,6 | **94,4** | **63,3** | 77,6 | **83,1** |
| Gemma3-12B | 85,2 | 67,1 | 43,7 | 23,7 | 81,9 | **80,0** | 91,5 | 59,8 | **86,8** | 77,8 |
| Llama-3.1-8B | 79,8 | 52,9 | 12,7 | 6,7 | 64,0 | 57,9 | 78,5 | 49,8 | 50,0 | 50,0 |
| Mistral-Nemo-12B | 67,9 | 49,1 | 12,9 | 8,5 | 61,6 | 49,5 | 75,3 | 47,3 | 42,5 | 39,2 |

**Tolkning:**
- **NorMistral-11B vinner på norsk-spesifikke ferdigheter** (idiomer, sentiment, norsk CSQA) — det er der finjusteringen faktisk hjelper.
- **Qwen3-15B og Gemma3-12B vinner på generativ norsk** (oppsummering, omskriving, åpenbok-QA) — de er sterkere modeller som *tilfeldigvis* er gode på norsk.
- **Merk at NorMistral ikke er best på NorRewrite/NorSumm.** Norsk finjustering gir ikke automatisk bedre generativ norsk.

### C.2.3 Norsk markedstest (m51.ai Lab)

| Modell | Størrelse | NorEval | Generell markedstest | Næringslivstest | Merking |
|---|---|---:|---:|---:|---|
| `m51Lab-NorskGemma4-31B` | 31B | **83,6 %** | 62 % | 19 % | ✅ ([modellkort](https://huggingface.co/dervig/m51Lab-NorskGemma4-31B), lisens oppgitt Apache-2.0) |
| `m51Lab-NorskMistral-119B` | 119B MoE | 76,8 % | 37 % | 8 % | ✅ |

**Merk:** 31B får **ikke** plass i 12 GB (Q4 ≈ 18–19 GB). Den er interessant bare som «hva er taket hvis vi senere får mer VRAM eller kjører på server». At den skårer 62 % på generell markedstest men bare 19 % på næringslivstest er en advarsel om at norsk finjustering ikke gir generell kompetanse. ✅

### C.2.4 Øvrige norske/nordiske modeller — status og hvorfor de ikke er toppkandidater

Briefen nevner flere familier. Her er hva jeg faktisk fant, og hvorfor de fleste faller utenfor 12 GB-vinduet eller mangler verktøyevne:

| Modell | Utgiver | Størrelse | Lisens | Status nov. 2026 | Vurdering |
|---|---|---:|---|---|---|
| **NB-Llama / NoTrAM-LLaMA 3.1 8B** (`NbAiLab/nb-notram-llama-3.1-8b-instruct`) | Nasjonalbiblioteket | 8B | Llama 3.1-community | Finjustert for instruksjon på bokmål **og nynorsk**, bevarer engelsk. Kunnskapskutt mai 2024 | ✅ Passer i 12 GB. **Reell kandidat** — men eldre grunnmodell og ingen dokumentert verktøybruk |
| **NorGPT-3B / NorGPT-3B-continue** (NorGLM) | NorwAI / NTNU | 3B | 🟡 sjekk | Kontinuerlig pretrent på 200 GB / ~25 mrd. tokens (norsk, dansk, svensk, tysk, engelsk). Ren **base-modell** | 🟡 For liten og ikke instruksjonstrent — ikke egnet som assistent uten egen SFT |
| **Viking 7B / 13B / 33B** | Silo AI + TurkuNLP + HPLT | 7B–33B | Apache-2.0 (sjekk) | Nordisk flerspråklig (fi/sv/da/no/is + engelsk + kode), 2 billioner tokens. Fortsatt primært **base-modeller** | 🟡 13B passer i Q4 (~8 GB), men base-modell → krever egen instruksjonstilpasning |
| **NorwAI-Mistral-7B / NorwAI-Mixtral-8x7B-Instruct** | NorwAI | 7B / 47B MoE | 🟡 | Beskrevet i NorwAIs tekniske rapport. **Merk:** i rapportens tabell 5 blir NorGPT slått av både GPT-3.5-Turbo og NB-GPT-J-6B på BLEU og ROUGE | 🟡 7B-versjonen er interessant; Mixtral får ikke plass |
| **Inkling** | Thinking Machines Lab | stor (open weights, juli 2026) | 🟡 sjekk | Lansert 15. juli 2026 med åpne vekter; DeepSeek-V3-inspirert arkitektur; sammenlignes med Nemotron 3 Ultra / Kimi K2.5–K2.6 | ❌ **For stor for 12 GB.** Relevant bare som API/ekstern referanse |
| **Llama 3.3 70B / Llama 4** | Meta | 70B+ | Llama-community | — | ❌ Plass. Llama 4-variantene er også for store for 12 GB i brukbar kvant |
| **Mistral / Mistral-Nemo 12B** | Mistral | 12B | Apache-2.0 | Mistral-Nemo-12B er med i NorEval-sammenligningen (NoReC 67,9 — svakest i feltet) | 🟡 Passer, men **dårligere norsk enn både NorMistral og Gemma 3** |
| **GLM / DeepSeek (distill)** | Zhipu / DeepSeek | 9B–32B | MIT/Apache (varierer) | — | 🟡 DeepSeek-distill 14B passer i Q4; norsk og verktøybruk ❓. GLM-9B er et mulig alternativ |
| **gpt-oss-20b** | OpenAI | 20B MoE | Apache-2.0 | Se §C.5 | ⚠️ Passer bare med offload |

**Mønster:** de norske modellene er enten (a) små og ikke instruksjonstrent (NorGPT-3B, Viking), (b) gode men på en eldre grunnmodell (NoTrAM-LLaMA 8B, kutt mai 2024), eller (c) for store (NorskGemma4-31B, NorskMistral-119B, Inkling). **NorMistral-11B er den eneste norske modellen som både er stor nok, instruksjonstrent, Apache-2.0 og har publiserte NorEval-tall.**

## C.3 Verktøybruk og strukturert output lokalt

### C.3.1 Hva som faktisk er testet (uavhengig, mai 2026)

[PyCon US 2026-field reports](https://github.com/madebygps/pycon26/blob/main/field-reports.md) — 11 oppgaver, `qwen3.5:9b` vs `gemma4:e4b`, begge Q4_K_M via Ollama:

| Test | qwen3.5:9b | gemma4:e4b |
|---|---|---|
| Enkelt verktøykall | ✅ works (4 s) | ✅ works (5 s) |
| Parallelle verktøykall | ✅ works (20 s) | ✅ works (10 s) |
| Multi-steg verktøyløkke | ✅ works (13 s) | ✅ works (15 s) |
| **Nested strukturert output (Pydantic)** | ✅ **works** (35 s) | ❌ **doesn't** — returnerte punktliste-prosa, Pydantic-parse feilet |
| Lite MCP-server | ✅ works | ✅ works |
| Multi-agent-orkestrering | ⚠️ needs help (glemte verktøy) | ⚠️ needs help (løkket `get_current_date` 6×) |
| Lang MCP-respons | ⚠️ needs help | ⚠️ needs help / ❌ |
| **Sum** | **6/11 works, 0 doesn't** | **4/11 works, 2 doesn't** |

**Konklusjon for Nimay:** `Qwen3.5-9B` er den eneste modellen i 12 GB-klassen med **uavhengig dokumentert** evne til både enkelt-, parallell- og multi-steg-verktøybruk **og** nestet JSON-schema-output. `Gemma 4` (E4B) feiler på strukturert output. Dette er et sterkt argument for Qwen3.5-9B som «verktøymodell», med en norsk-tunet modell som «samtalemodell».

### C.3.2 Strukturert output — mekanismene

| Mekanisme | Hvor | Status på Arc | Merking |
|---|---|---|---|
| **GBNF-grammatikk** | llama.cpp (`--grammar`, `--grammar-file`, JSON-schema→GBNF) | Fungerer, modellagnostisk | ✅ |
| **xgrammar** | SGLang XPU (installeres bevisst `--no-deps`), vLLM | Tilgjengelig på XPU | ✅ (installert) / 🟡 (testet?) |
| **Outlines / llguidance** | llama.cpp-server | Fungerer | 🟡 |
| **Native function calling** | Qwen3.5, Gemma 4 (dokumentert i [Gemma-docs](https://gemma.ai/get-started/capabilities/function-calling/)) | Modellavhengig | ✅ |

**Viktig fallgruve:** en fersk studie — *«Schema Constraints, Not Model Capability: A Reproducible Study of Pre-Inference Tool-Calling Failures in llama.cpp»* ([Zenodo, 2026](https://zenodo.org/records/21816845)) — finner at **feilene i llama.cpp-verktøykall ofte ligger i schema-konfigurasjonen, ikke i modellen**. Det betyr: før du bytter modell fordi verktøykall feiler, verifiser at GBNF/JSON-schemaet er riktig generert. ✅ (at studien finnes) / 🟡 (generaliserbarhet)

### C.3.3 Hva «verktøybruk» krever i praksis på B580

1. **Modell med pålitelig JSON:** Qwen3.5-9B (dokumentert), eller en hvilken som helst modell + GBNF-grammatikk (tvinger formatet).
2. **Server med grammar-støtte:** `llama-server` har det; vLLM/SGLang har det via xgrammar (XPU: bekreftet installert).
3. **Kort kontekst per kall:** på 12 GB er KV-cachen dyrebar. Verktøykall bør bruke korte systemprompter og `--parallel`-slots med begrenset kontekst.

## C.4 Multi-bruker: continuous batching, paged KV og isolasjon

### C.4.1 Hva stackene gir

| Egenskap | llama.cpp server | vLLM XPU | SGLang XPU |
|---|---|---|---|
| Continuous batching | 🟡 (delvis — «slots» er kontinuerlige, men ikke ekte dynamisk batching) | ✅ (verifisert: `max-num-seqs`, chunked prefill) | ✅ |
| Paged KV-cache | ❌ (KV per slot, ikke sider) | ✅ (verifisert: 71 280 tokens KV-blokker) | ✅ (RadixAttention + `--page-size` 32/64/128) |
| Prefix-caching på tvers av brukere | ❌ | ✅ (men **deler** blokker — personvernrisiko) | ✅ (Radix — samme risiko) |
| Per-bruker KV-isolasjon | ✅ (hver slot har egen KV) | ⚠️ (blokker kan deles ved prefix-treff) | ⚠️ (samme) |
| Kvantisert KV-cache | ✅ (`-ctk q8_0 -ctv q8_0`) | 🟡 (avhenger av XPU-støtte) | 🟡 |
| Modenhet på B580 | ✅ (verifisert) | 🟡 (kjører, skjør) | 🟡 (3 modeller verifisert) |

### C.4.2 Isolasjon — den viktige nyansen

**Prefix-caching er en personvernrisiko i multi-bruker.** Både vLLM og SGLang gjenbruker KV-blokker som er identiske mellom forespørsler. Det er en stor ytelsesgevinst for et felles systemprompt — men hvis to brukere deler en prefiks som inneholder *brukerens egne data*, kan blokker lekke på tvers. 

For Nimay, som skal være en **lokal, norsk assistent** (sannsynligvis med personopplysninger), er anbefalingen:

1. **llama.cpp server med `--parallel N`** gir ekte per-slot KV-isolasjon. Enkleste, tryggeste valg for 2–4 brukere på 12 GB. ✅
2. Hvis du går til vLLM/SGLang: **skru av prefix-caching** (`--no-enable-prefix-caching` i vLLM) eller scope det per bruker/sesjon.
3. **KV-kvantisering** (`-ctk q8_0 -ctv q8_0` i llama.cpp) halverer KV-budsjettet med minimal kvalitetstap — dette er den enkleste måten å få plass til flere brukere på 12 GB. 🟡

### C.4.3 VRAM-budsjett for 3 brukere på B580

| Post | Størrelse | Merknad |
|---|---:|---|
| Modell Q4_K_M (9B) | 5,5 GB | Fast |
| Kontekst-buffere | ~0,5 GB | Compute buffers |
| Driver/overhead | ~0,8 GB | Windows |
| KV-cache, 3 slots × 4k tokens, FP16 | ~1,5 GB | 3 × 4096 × 128 KiB |
| KV-cache, 3 slots × 4k tokens, Q8 | ~0,75 GB | Anbefalt |
| **Sum (Q8 KV)** | **~7,6 GB** | **God margin** |
| **Sum med 8k kontekst per slot (Q8)** | **~9,1 GB** | Fortsatt OK |
| **Sum med 16k kontekst per slot (FP16)** | **~11,5 GB** | For tett på taket |

**Konklusjon:** 3–4 samtidige brukere med 4–8k kontekst på en 9B Q4-modell er **realistisk på B580**, forutsatt Q8-KV og at du ikke samtidig kjører STT/TTS på samme GPU. Skal du kjøre whisper + TTS + LLM på samme 12 GB, må LLM-budsjettet ned til ~7 GB → 8B Q4 med 2–3 slots.

## C.5 Kandidattabell — 5 modeller for 12 GB, norsk + verktøy

| # | Modell | Størrelse | Lisens | Q4-fotavtrykk | Norsk | Verktøy/JSON | Merking |
|---|---|---|---:|---:|---|---|---|
| **1** | **Qwen3.5-9B** | 9B dense | **Apache-2.0** | ~5,5 GB | Sterk flerspråklig; ikke norsk-tunet. Qwen3-15B skåret 94,4 på NorOBQA_NB | **Best dokumentert:** 6/11 works, nestet JSON OK | ✅ |
| **2** | **NorMistral-11B-thinking** | 11B | **Apache-2.0** | ~6,7 GB | **Best på norsk-spesifikke oppgaver** i sin klasse (NorIdiom 55,7, NoReC 86,3) | 🟡 uverifisert; «thinking»-modell gir lengre svar | ✅ (kort) / 🟡 (verktøy) |
| **3** | **Gemma 4 12B Unified QAT** | 12B | **Gemma Terms of Use** (ikke OSI) | ~7,0 GB | Gemma 4-base skårer 89,3 NOR (26B/A4B); 12B ikke separat målt | ✅ dokumentert function calling; ❌ svak på nestet JSON (E4B) | 🟡 |
| **4** | **borealis-12b** (NbAiLab) | 12B | 🟡 (Gemma-avledet; sjekk kortet) | ~7,0 GB | Norsk-tunet; 12B er «minimum viable» for sikkerhet per audit | 🟡 uverifisert | 🟡 |
| **5** | **gpt-oss-20b** | 20B MoE (~3,6B active) | **Apache-2.0** | ~12–13 GB (MXFP4) | Engelsk-dominert; norsk 🟡 | Sterk resonnering; verktøy 🟡 | ✅ (lisens) / 🟡 (passer dårlig i 12 GB) |

**Ikke anbefalt for 12 GB:** Llama 3.3 70B (plass), DeepSeek-distill 32B (plass), NorskGemma4-31B (plass), NorskMistral-119B (plass). De er server-modeller, ikke B580-modeller.

---

# D. Konklusjoner

## D.1 Hvilken Arc-backend vi bør prøve først

**Rekkefølge, med begrunnelse:**

### 1️⃣ llama.cpp SYCL — prøv denne først (uke 1)

**Hvorfor:** Det er den eneste stacken som er (a) offisielt verifisert for Arc B580, (b) har ferdig Windows-binær som ikke krever oneAPI-installasjon, (c) har dokumenterte K-quant- og IQ-støtte, (d) har Flash-Attention og ferske 2026-optimaliseringer, og (e) har målte B580-tall fra uavhengig tredjepart (53 tok/s på 8B Q4_K_M, 30 tok/s på 35B MoE).

**Konkret plan:**
1. Last ned `llama-bXXXX-bin-win-sycl-x64.zip` fra llama.cpp-releases.
2. Verifiser: `llama-ls-sycl-device.exe` → 160 compute units, ~12,8 GB.
3. Kjør `llama-bench` på **Qwen3.5-9B Q4_K_M** og **NorMistral-11B Q4_K_M**.
4. Sammenlign mot båndbreddetaket (§A.10.3). Forvent 35–50 tok/s for 9B, 30–40 for 11B.
5. Slå på `GGML_SYCL_DEBUG=1` og bekreft at `ggml_sycl` faktisk brukes.

**Fallback hvis SYCL feiler:** Vulkan-binæren (samme oppsett, `-ngl 99`). Forvent ~halv genereringshastighet, men det beviser at modellen og kvanten fungerer.

### 2️⃣ OpenVINO GenAI — for STT og TTS (uke 1–2, parallelt)

**Hvorfor:** nb-whisper-medium finnes allerede som OpenVINO INT8-IR (`josteinbe/nb-whisper-medium-ov-int8`), Kokoro-TTS finnes som Arc-bygg, og OpenVINO er den eneste veien jeg fant med **ferdige, navngitte Arc-bygg** for tale. For STT/TTS er modellene så små at 12 GB ikke er en skranke — det er latens og CPU-overhead som gjelder.

### 3️⃣ SGLang XPU — hvis dere trenger ekte multi-bruker-server (måned 1–2)

**Hvorfor:** Eneste serveringsstack med «verifisert på Arc B580» i offisiell doc, paged KV, continuous batching, `intel_xpu`-attention og xgrammar. **Men:** kun 3 modeller, BF16-only, kildebygging, og du må sannsynligvis kjøre det på Debian-serveren — som ikke har Arc-kortet. Det betyr at dette bare er relevant hvis dere flytter B580 til serveren eller aksepterer 3B-modeller.

### 4️⃣ vLLM XPU — bare som eksperiment

Fungerer, har paged KV (verifisert), men BF16-kravet + AWQ-mangelen + Qwen3.5-krasjet gjør den uegnet som primærvei i 2026. Hold den som «hvis vi trenger OpenAI-API med batching og kan leve med 3B».

### ❌ Ikke bruk: IPEX-LLM, LM Studio, xpu-smi

- **IPEX-LLM:** arkivert januar 2026. ✅
- **LM Studio:** historisk ustabilt på Arc; ingen B580-bekreftelse. 🟡
- **xpu-smi:** enumererer ikke B580. ✅ (issue #92)

## D.2 Hvilke STT-modeller som bør testes for norsk

**Test fire, i denne rekkefølgen:**

| Prioritet | Modell | Hvorfor | Forventet |
|---|---|---|---|
| **1** | `NbAiLab/nb-whisper-large` | Referansen. 2,2 % på NST mot 6,8 % for large-v3. Apache-2.0. GGML/ONNX tilgjengelig | Best WER, tyngst (1,55B) |
| **2** | `NbAiLab/nb-whisper-large-verbatim` | Bevarer tall/datoer bedre — kritisk for en assistent som skal handle | Litt høyere WER, mye bedre for Nimay |
| **3** | `NbAiLab/nb-whisper-large-distil-turbo-beta` | 756M, 1,07× turbo-hastighet, 8,65 % FLEURS. Best latens/WER-avveining | Raskest, ~3 pp dårligere |
| **4** | `NbAiLab/nb-whisper-medium` | CPU/edge-fallback, finnes som OpenVINO INT8 | Svakere, men kjører overalt |

**Som benchmark, ikke kandidat:** `openai/whisper-large-v3-turbo` (8,94 % FLEURS — nb-whisper large slår den med 3,3 pp).

**Ikke test:** Parakeet TDT v3 (ingen norsk), Canary (ingen norsk), Kyutai (en/fr), Moonshine (en), SenseVoice (zh/ja/ko), distil-whisper (en). VibeVoice-ASR er den eneste ikke-Whisper-kandidaten som lister norsk — verdt en senere test, men stor modell (≥7B, usikker størrelse) og ukjent norsk-WER gjør den til en «måned 3»-oppgave. ❓

**VAD:** Silero VAD v6.2.3 (ONNX). **Streaming:** whisper.cpp `whisper-stream` med nb-whisper GGML, deretter WhisperLiveKit hvis du trenger web-UI.

## D.3 Tre–fem konkrete LLM-kandidater med lisens og størrelse

| # | Modell | Parametre | Lisens | Q4_K_M | Rolle i Nimay |
|---|---|---|---:|---:|---|
| **1** | **Qwen3.5-9B** | 9B dense | **Apache-2.0** | ~5,5 GB | **Primær verktøymodell.** Eneste i klassen med uavhengig dokumentert multi-steg-verktøybruk + nestet JSON |
| **2** | **NorMistral-11B-thinking** | 11B dense | **Apache-2.0** | ~6,7 GB | **Primær norsk-samtalemodell.** Best dokumentert norsk (NoReC 86,3 / NorIdiom 55,7). GGUF + Ollama-modelfil finnes |
| **3** | **Gemma 4 12B Unified QAT** | 12B dense | **Gemma Terms of Use** | ~7,0 GB | Bredt alternativ; dokumentert function calling; QAT gir god kvalitet per GB. Ikke OSI-lisens |
| **4** | **borealis-12b** (NbAiLab) | 12B dense | 🟡 sjekk (Gemma-avledet) | ~7,0 GB | Norsk-tunet, 12B = «minimum viable» sikkerhetsterskel per Borealis-auditen |
| **5** | **gpt-oss-20b** | 20B MoE (~3,6B active) | **Apache-2.0** | ~12–13 GB (MXFP4) | Sterk resonnering, men **for stor for 12 GB** — kun med offload (17–22 tok/s). Ikke førstevalg |

**Anbefalt kombinasjon for Nimay v1:**
- **Verktøy/JSON/planlegging:** Qwen3.5-9B Q4_K_M
- **Norsk samtale og formulering:** NorMistral-11B Q4_K_M
- **Benchmark/verifisering:** Gemma 4 12B QAT

Kjør dem **ikke samtidig** på 12 GB (5,5 + 6,7 = 12,2 GB). Bytt modell per modus, eller la llama.cpp-serveren laste én av gangen med `--parallel`-slots.

## D.4 Hva vi ikke vet (og bør undersøke neste)

| Spørsmål | Status | Neste steg |
|---|---|---|
| Norsk TTS av god kvalitet på Arc | ❓ | Egen research: Kokoro norsk? Piper `no_NO`? Språkbanken-stemmer? |
| Faktisk tok/s for nb-whisper-large på B580 (Vulkan/OpenVINO) | ❓ | Mål RTF på 10 norske lydklipp |
| Om Qwen3.5-9B er like god på *norsk* verktøybruk som engelsk | ❓ | Lag 20 norske verktøykall-oppgaver og mål |
| Om NorMistral-11B støtter verktøykall i det hele tatt | ❓ | Test med GBNF + 10 oppgaver |
| Om SGLang-XPU faktisk fungerer på B580 i dag (doc er fra des. 2025) | 🟡 | Prøv å bygge fra kilde på Debian-serveren — men den har ikke Arc |
| Om `borealis-12b`-lisensen tillater kommersiell bruk | 🟡 | Les modellkortet |
| Om VibeVoice-ASR er brukbar på norsk | ❓ | Test mot FLEURS nb_no |

## D.5 Risiko-oppsummering for hele stacken

| Risiko | Sannsynlighet | Konsekvens | Tiltak |
|---|---|---|---|
| Stille CPU/host-fallback gir «det fungerer, bare tregt» | **Høy** | Høy | §A.10-sjekklisten, alltid |
| 12 GB er for lite for 12B + STT + TTS samtidig | **Høy** | Middel | Sekvensiell modellasting, Q8-KV |
| IPEX-LLM-låsing (hvis noen finner en gammel guide) | Middel | Høy | Dokumentér at den er arkivert |
| vLLM/SGLang XPU er BF16-only → 8B+ får ikke plass | **Høy** | Middel | Bruk llama.cpp for LLM, OpenVINO for tale |
| Norsk WER på dialekt er 3–5× verre enn på lest bokmål | **Høy** | Høy | Verbatim-modell + brukerbekreftelse på handlinger |
| Prefix-caching lekker KV mellom brukere | Middel | **Høy** (personvern) | Slå av, eller bruk llama.cpp-slots |
| Norsk TTS finnes ikke med god nok kvalitet | Middel | Middel | Tidlig prototype, ellers ekstern TTS |

---

# E. Kilder

## A — Arc-stack

- Intel ARK, Arc B580-spesifikasjoner — https://www.intel.com/content/www/us/en/products/sku/241598/intel-arc-b580-graphics/specifications.html
- llama.cpp SYCL-backend-dokumentasjon — https://github.com/ggml-org/llama.cpp/blob/master/docs/backend/SYCL.md
- llama.cpp-diskusjon «Current status of Intel Arc GPUs for llama.cpp» — https://github.com/ggml-org/llama.cpp/discussions/12570
- llama.cpp PR #23187 (SYCL MTP-offload, B580 VRAM-observasjoner) — https://github.com/ggml-org/llama.cpp/pull/23187
- Phoronix: «Intel Ending Development Of BigDL» (IPEX-LLM arkivert jan. 2026) — https://www.phoronix.com/news/Intel-Ending-BigDL
- Nexenek/ipex-llm (community-fork) — https://github.com/Nexenek/ipex-llm
- SGLang XPU-dokumentasjon (verifisert på B580) — https://docs.sglang.de/platforms/xpu.html
- vLLM XPU-installasjon — https://github.com/vllm-project/vllm/blob/main/docs/getting_started/installation/gpu.xpu.inc.md
- vLLM issue #36350 (Qwen3.5 krasjer på B580) — https://github.com/vllm-project/vllm/issues/36350
- vLLM issue #41469 (AWQ feiler på B580) — https://github.com/vllm-project/vllm/issues/41469
- intel/xpumanager issue #92 (xpu-smi enumererer ikke B580) — https://github.com/intel/xpumanager/issues/92
- intel/compute-runtime issue #947 (kjernekompilering feiler på B580) — https://github.com/intel/compute-runtime/issues/947
- touch-sp: Vulkan vs SYCL på B580, feb. 2026 — https://touch-sp.hateblo.jp/entry/2026/02/22/183744
- touch-sp: Vulkan vs SYCL på B580, sep. 2026 — https://touch-sp.hateblo.jp/entry/2026/09/03/205841
- inferzero: Xe2-tuning for B580/B60/B70 — https://github.com/rizagp/inferzero/blob/main/docs/xe2-tuning.md
- arXiv 2605.29752: «From Roofline to Ruggedness» (BF16 GEMM på B580 med sycl-tla) — https://arxiv.org/abs/2605.29752
- Bonsai community-benchmark, B580 Windows SYCL — https://atomgit.com/GitHub_Trending/bo/Bonsai-demo/blob/main/community-benchmarks/bonsai2/sycl-arc-b580-12gb-windows.md
- OpenArc (OpenVINO-server for LLM/Whisper/Kokoro/Qwen3-ASR) — https://github.com/SearchSavior/OpenArc
- kokoro-onnx for Intel Arc — https://github.com/nicole-dsouza/kokoro-onnx
- nb-whisper-medium OpenVINO INT8 — https://huggingface.co/josteinbe/nb-whisper-medium-ov-int8
- ONNX Runtime GenAI Intel-guide — https://huggingface.co/onnx-community/WebWorld-8B-Onnx/blob/main/INTEL_NPU_GUIDE.md
- Intel AI Playground (audio-modus, Arc-krav) — https://game.intel.com/stories/introducing-ai-playground/ , https://hysenlabs.com/projects/intel-ai-playground
- Ollama issue #19301 (Vulkan på Arc, uklar akselerasjonsstatus) — https://github.com/ollama/ollama/issues/19301
- LM Studio/Vulkan-erfaringer på Arc — https://huggingface.co/datasets/John6666/forum3/blob/main/intel_a770_gpu_llm_1.md
- xpumanager/Level Zero `ze-monitor` — se issue #92 over

## B — Norsk STT

- NbAiLab/nb-whisper-large (Apache-2.0, GGML/ONNX) — https://huggingface.co/NbAiLab/nb-whisper-large
- NbAiLab/nb-whisper-large-distil-turbo-beta (756M) — https://huggingface.co/NbAiLab/nb-whisper-large-distil-turbo-beta
- NbAiLab/nb-whisper-small-beta (CC-BY-4.0 for beta-variantene) — https://huggingface.co/NbAiLab/nb-whisper-small-beta
- «Whispering in Norwegian» (arXiv 2402.01917) — NST-WER 2,2 % vs 6,8 %
- YPAI: European Dialect ASR Benchmark Q3 2026 — https://ypai.ai/blog/data-engineering/european-dialect-asr-benchmark/
- hex PR #1173 (FLEURS nb_no: nb-whisper 5,62 %, distil-turbo 8,65 %, large-v3-turbo 8,94 %) — https://github.com/anomalyco/hex/pull/1173
- nvidia/parakeet-tdt-0.6b-v3 (25 språk, **ikke norsk**) — https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3
- microsoft/VibeVoice-ASR (50+ språk inkl. `no`) — https://huggingface.co/microsoft/VibeVoice-ASR
- kyutai/stt-2.6b-en (engelsk-only) — https://huggingface.co/kyutai/stt-2.6b-en
- Whisper streaming / WhisperLiveKit (99+ språk inkl. norsk) — https://assemblyai.docs.buildwithfern.com/docs/streaming/whisper-streaming
- Silero VAD-versjoner (v6.0 → v6.2.3) — https://www.cekura.ai/blogs/what-is-silero-vad
- num2words norsk støtte — https://github.com/savoirfairelinux/num2words/pull/484
- onnx-community/nb-whisper-small-ONNX — https://huggingface.co/onnx-community/nb-whisper-small-ONNX

## C — Norske LLM-er

- NorMistral-11B-thinking GGUF (Apache-2.0, NorEval-tall) — https://huggingface.co/norallm/normistral-11b-thinking-gguf
- «Fluent Alignment with Disfluent Judges» (arXiv 2512.08777) — https://arxiv.org/abs/2512.08777
- NorEval (arXiv 2504.07749)
- Borealis-auditen, SimulaMet, mai/aug. 2026 — https://sushantgautam.github.io/links/borealis-audit-august-2026.html
- m51Lab-NorskGemma4-31B (NorEval 83,6 %) — https://huggingface.co/dervig/m51Lab-NorskGemma4-31B , https://m51.ai/en/lab/open-source-markedstest
- NorwAI tekniske rapport (NorGPT, NorwAI-Mistral/Mixtral) — https://arxiv.org/html/2601.03034v2
- NbAiLab/nb-notram-llama-3.1-8b-instruct (norsk instruksjonstilpasset Llama 3.1 8B, bokmål + nynorsk) — https://huggingface.co/NbAiLab/nb-notram-llama-3.1-8b-instruct
- NorGLM/NorGPT-3B og NorGPT-3B-continue — https://huggingface.co/NorGLM/NorGPT-3B , https://huggingface.co/NorGLM/NorGPT-3B-continue
- Viking (Silo AI / TurkuNLP / HPLT), 7B–33B, nordisk — https://huggingface.co/HPLT/gpt-33b-nordic-prerelease , https://osai-index.eu/model/viking/
- Inkling modellkort (Thinking Machines Lab, 15. juli 2026, åpne vekter) — https://thinkingmachines.ai/model-card/inkling/
- PyCon US 2026 field reports (qwen3.5:9b vs gemma4:e4b verktøybruk) — https://github.com/madebygps/pycon26/blob/main/field-reports.md
- «Schema Constraints, Not Model Capability» (llama.cpp tool-calling-feil, 2026) — https://zenodo.org/records/21816845
- Gemma 4 function calling-dokumentasjon — https://gemma.ai/get-started/capabilities/function-calling/
- xgrammar (strukturert generering, brukt av SGLang/vLLM XPU) — https://github.com/mlc-ai/xgrammar
- «Small Languages, Big Models» (NoDaLiDa 2025, NorMistral-grunnlag) — https://aclanthology.org/2025.nodalida-1.61/

---

*Rapporten er ren research. Ingenting er installert, ingen eksisterende installasjoner er endret. Neste steg er å kjøre verifikasjonssprinten i §A.10.4 og deretter beslutte backend.*
