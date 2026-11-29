# 08 — VoxCPM2 i Q8_0 GGUF på Intel Arc B580 (Vulkan)

**Prosjekt:** Nimay, fase 2, oppgave 1
**Maskin:** `DESKTOP-O016JMG` — Windows 11, Intel Core i7-11700K (16 tråder), 15,9 GB RAM, Intel Arc B580 12 GB (driver 32.0.101.8974)
**Kjøretid:** llama.cpp-omni @ `d364fca45a79728f979909234e542d48853efce8` (2026-11-28), ggml 0.13.1, Vulkan-backend
**Modell:** `DennisHuang648/VoxCPM2-GGUF` @ `169f64d8` — BaseLM **Q8_0** (1,61 GiB) + Acoustic **F16** (1,70 GiB)
**Sammenlignes med:** `openbmb/VoxCPM2` (PyTorch bf16, torch 2.15.0+xpu) på samme maskin
**Dato:** 2026-11-29
**Arbeidsmappe:** `F:\nimay\voxcpm-gguf` (modeller i `models\`, bygg i `build-vulkan\`, lyd i `out\`)

---

## 0. Kort oppsummering

| Spørsmål | Svar |
|---|---|
| Finnes det Q8_0 GGUF for VoxCPM2? | **Ja** — to kandidater, se §1. Jeg brukte `DennisHuang648/VoxCPM2-GGUF` (BaseLM Q8_0 + Acoustic F16) |
| Bygde kjøretiden på Windows? | **Ja**, men **ikke uten to kilde-rettelser** — fork-en kompilerer ikke med MSVC som den er (§2.3, §7) |
| Bruker den Arc B580 / Vulkan? | **Ja** — `Vulkan0 | Intel(R) Arc(TM) B580 Graphics`, 29/29 lag på GPU, 4,88 GB dedikert VRAM (median), **83 % GPU-utnyttelse** (median) |
| RTF (Q8, 15 setninger) | **median 0,648**, min 0,638, **maks 0,677** — altså **~1,54× sanntid**, svært stabilt |
| RTF original (bf16, samme maskin, samme 15 setninger) | median 1,456, maks 1,897 → **Q8 er 2,2× raskere** |
| TTFA (streaming) | **187 ms** median (182–262 ms) |
| VRAM (OS-dedikert, samme metode begge) | Q8 **5,79 GB** maks / 4,88 GB median — bf16 **6,39 GB** maks |
| RAM (prosess-arbeidssett) | Q8 **1,69 GB** — bf16 **10,8 GB** |
| Kaldstart / varm start | Q8 **40,6 s** første kjøring noensinne (tomt shader-cache), **3,8 s** varm · bf16 **73,2 s** første / **58,7 s** andre |
| WER (nb-whisper-large) | Q8 **10,66 %** (15 setn.) / 8,67 % (13 setn.) mot bf16-B580 **8,90 %** / 8,21 % og 4080-bf16 **16,58 %** (13 setn.) |
| Holder kvaliteten? | **Ja, hørbart nær bf16 etter det jeg kan måle** — WER-skiller 1,8 pp (men seed-støy på ±6 pp på fem setninger, se §6.2), samme total lydlengde (126,6 s vs 125,0 s), RMS 0,079 vs 0,076. **Ingen har lyttet ennå** |
| Produksjonsklart? | **Nei ennå** — se §8 (lytting, kontekststørrelse/VRAM, streaming-RTF, delt GPU) |

Alle WAV-er, `results.json`, `asr.json`, `audio-compare.json`, GPU-prøver og logger ligger i `samples/voxcpm2-q8/`, og en lyttbar kopi i `demo/voxcpm-q8/`.

---

## 1. Valg av GGUF-variant

To kandidater ble sjekket mot Hugging Face-API-et (begge finnes, begge er ekte Q8):

| Repo | Filer | Størrelse | Kjøretid | Merknad |
|---|---|---|---|---|
| `DennisHuang648/VoxCPM2-GGUF` (opprettet 2026-06-19, 49 756 nedlastinger, 22 likes) | `VoxCPM2-BaseLM-Q8_0.gguf`, `VoxCPM2-Acoustic-F16.gguf` (+ F16 BaseLM) | 1,61 GiB + 1,70 GiB = **3,55 GB** | [llama.cpp-omni](https://github.com/tc-mb/llama.cpp-omni) `tools/omni/voxcpm2` | Konvertert med fork-ens egen `convert_voxcpm2_to_gguf.py`; `voxcpm.*`-metadata; CLI har `--stream`, `--steps`, `--cfg`, `--seed`, voice cloning |
| `cstr/voxcpm2-GGUF` (CrispASR, 12 377 nedlastinger) | `voxcpm2-q8_0.gguf`, `voxcpm2-q8_0-locdit-f16.gguf` m.fl. | 2,83 GB / 3,03 GB | [CrispASR](https://github.com/CrispStrobe/CrispASR) `crispasr -m ... --tts` | Ett fil-par i stedet for to; Vulkan-oppskrift og Intel B390-erfaring dokumentert i modellkortet |

**Valget falt på `DennisHuang648` + llama.cpp-omni**, fordi:

1. Det er samme kodebase-familie som allerede er bygget på maskinen med Vulkan (ZONOS3, se `06-zonos3-ggml-bygg.md`) — samme `cmake -DGGML_VULKAN=ON`-oppskrift og samme MSVC/Vulkan-miljø.
2. `voxcpm2-cli` er et lite, målrettet binærtre (2 static libs + én exe), ikke en hel ASR-suite.
3. Modellkortet oppgir eksplisitt Q8_0 som «recommended» for BaseLM, og akustikk-delen er F16 — altså bare BaseLM er kvantisert, som er nettopp den delen cstr også holder i Q8_0.

CrispASR ble **ikke** bygget eller prøvd. Det er en dokumentert begrensning i denne rapporten (§8).

### 1.1 Filer, hasher og verifisering

Lastet ned med `huggingface_hub.hf_hub_download` (CLI-en er fjernet i huggingface_hub 2.5.0), `HF_HOME=F:\nimay\hf`, `local_dir=F:\nimay\voxcpm-gguf\models`:

| Fil | Bytes | SHA-256 (lokal fil) |
|---|---|---|
| `VoxCPM2-BaseLM-Q8_0.gguf` | 1 727 309 920 | `0113177ABD11303503BF0B705E1613EC5F0A8508CC74A7DFD0F99312B962A962` |
| `VoxCPM2-Acoustic-F16.gguf` | 1 825 096 352 | `5BDE898488AD635FF55D24DA53543768FA33D5E5CDC538CE190E5EF831038E85` |

At filnavnet faktisk er Q8_0 ble **verifisert i fila**, ikke antatt (liten egen GGUF-parser, `tools\gguf_info.py`):

```
VoxCPM2-BaseLM-Q8_0.gguf:  gguf v3, 257 tensors, 33 kv
  general.architecture          = minicpm4
  general.file_type             = 7            ← Q8_0
  general.quantization_version  = 2
  tensor types: Q8_0 198 tensors, F32 59 tensors   (1,724 GB)

VoxCPM2-Acoustic-F16.gguf: gguf v3, 559 tensors, 25 kv
  general.architecture          = voxcpm-acoustic
  voxcpm.model_version          = 2.0
  voxcpm.audiovae.out_sample_rate = 48000
  voxcpm.patch_size             = 4
  tensor types: F16 492 tensors, F32 67 tensors    (1,825 GB)
```

`llama_model_loader` bekrefter det samme ved kjøring: `print_info: file type = Q8_0`, `file size = 1.61 GiB (8.50 BPW)`, `type f32: 59`, `type q8_0: 198`.

---

## 2. Bygging av kjøretiden

### 2.1 Miljø (gjenbrukt fra ZONOS3-oppskriften)

```powershell
$env:PATH = "C:\VulkanSDK\1.4.363.0\Bin;" + $env:PATH
$env:VULKAN_SDK = 'C:\VulkanSDK\1.4.363.0'
cmd /c '"C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat" >nul 2>&1 && set' |
  ForEach-Object { if ($_ -match '^([^=]+)=(.*)$') { Set-Item -Path ("env:" + $matches[1]) -Value $matches[2] } }
```

| Verktøy | Versjon |
|---|---|
| cl.exe | MSVC 19.44.35229 (VS 2022 17.14) |
| CMake | 4.4.5 |
| Ninja | 1.13.2 |
| glslc | shaderc v2026.4 (Vulkan SDK 1.4.363.0) |

### 2.2 Kommandoene

```powershell
git clone --depth 1 --recurse-submodules --shallow-submodules `
  https://github.com/tc-mb/llama.cpp-omni.git F:\nimay\voxcpm-gguf\src\llama.cpp-omni

cmake -S F:\nimay\voxcpm-gguf\src\llama.cpp-omni -B F:\nimay\voxcpm-gguf\build-vulkan `
      -G Ninja -DCMAKE_BUILD_TYPE=Release -DGGML_VULKAN=ON -DLLAMA_CURL=OFF -DLLAMA_BUILD_TESTS=OFF
cmake --build F:\nimay\voxcpm-gguf\build-vulkan -j 16 --target voxcpm2-cli voxcpm2-bench
```

CMake fant Vulkan selv:

```
-- Found Vulkan: C:/VulkanSDK/1.4.363.0/Lib/vulkan-1.lib (found version "1.4.363") found components: glslc glslangValidator
-- GL_KHR_cooperative_matrix supported by glslc
-- GL_NV_cooperative_matrix2 supported by glslc
-- GL_EXT_integer_dot_product supported by glslc
-- GL_EXT_bfloat16 supported by glslc
-- Including Vulkan backend
-- ggml version: 0.13.1
```

### 2.3 To MSVC-rettelser var nødvendige

Fork-en er utviklet på Linux/macOS og **kompilerer ikke med MSVC uten rettelser**:

| Fil | Problem | Rettelse |
|---|---|---|
| `src/llama-mmap.h` | `std::string path() const;` uten `#include <string>` → `error C2039: 'string': is not a member of 'std'` (header rekkefølge redder den på libstdc++) | la til `#include <string>` |
| `src/llama-moe-slot.cpp` | bruker POSIX `struct iovec`/`ssize_t`/`preadv`; `readv_span()` har en `#ifdef _WIN32`-gren som bruker `_read`, men `iovec`/`ssize_t` er aldri definert på Windows → 15+ følgefeil | la til i `_WIN32`-blokka: `typedef intptr_t ssize_t;` (med `_SSIZE_T_DEFINED`-vakt) og `struct iovec { void * iov_base; size_t iov_len; };` |

Begge er minimale og påvirker ikke VoxCPM2-koden (MoE-slot-stien brukes ikke av en tett 2B-modell). De ligger som kommenterte `Nimay Windows/MSVC fix`-blokker i kildekatalogen på B580.

### 2.4 Byggetid og artefakter

| | |
|---|---|
| Konfigurering | 25–30 s |
| ggml + Vulkan-shadere | ~3,5 min (første forsøk, `ggml-vulkan.dll` 58,5 MB) |
| llama + omni + voxcpm2-verktøy etter rettelsene | **66,4 s** (195 mål, `-j 16`) |
| Byggmappe | 614 MB |
| Binære | `build-vulkan\bin\voxcpm2-cli.exe` (269 kB), `voxcpm2-bench.exe` (246 kB), `llama.dll`, `llama-common.dll`, `ggml*.dll` |

**Egen benk-harness:** fork-en har ingen «generate N setninger og mål»-modus, og `llama-tts-server`-målet som README-en nevner finnes **ikke** i denne commiten (`tools/tts` er MiniCPM-o TTS). Derfor la jeg til `tools/omni/voxcpm2/voxcpm2_bench.cpp` (~190 linjer) + ett CMake-mål. Den laster modellen én gang, gjør ett oppvarmingskall, og måler per setning:

- **ikke-streaming:** `generate()` med klokke rundt kallet → gen-tid, lydlengde, RTF, RMS/peak, 32-bit float-WAV
- **streaming:** `generate_streaming()` med tidsstempel i første callback → **TTFA**, total, streaming-RTF

Styringen ligger i `F:\nimay\voxcpm-gguf\tools\` (`build.ps1`, `run-bench.ps1`, `cli-compare.ps1`, `pt_orig.py`), og alle kommandoene er gjengitt i §9.

---

## 3. Bevis på at Vulkan/GPU faktisk brukes

Ingenting her er antatt — hvert punkt er en logglinje eller en måling.

1. **ggml enumererer Vulkan-enheten** (identisk linje som i ZONOS3-kjøringen):
   ```
   ggml_vulkan: Found 1 Vulkan devices:
   ggml_vulkan: 0 = Intel(R) Arc(TM) B580 Graphics (Intel Corporation) | uma: 0 | fp16: 1 | bf16: 0 |
                 warp size: 32 | shared memory: 49152 | int dot: 1 | matrix cores: KHR_coopmat
   ```
2. **Runtime-en velger Vulkan-backend for alle delmodellene:** `VoxCPM2Runtime: custom component backend=Vulkan0`
3. **llama.cpp legger modellen på Vulkan:** `llama_prepare_model_devices: using device Vulkan0 (Intel(R) Arc(TM) B580 Graphics) ... 11349 MiB free`, `load_tensors: offloaded 29/29 layers to GPU`, `Vulkan0 model buffer size = 1491.61 MiB`, og KV-cachen: `llama_kv_cache: layer 0..27: dev = Vulkan0`, `Vulkan0 KV buffer size = 896.00 MiB`.
4. **Dedikert GPU-minne for prosessen** (WMI `Win32_PerfFormattedData_GPUPerformanceCounters_GPUProcessMemory`, `DedicatedUsage`, samplet hvert ~0,5 s): **median 4 879 MB, maks 5 786 MB**. En CPU-kjøring ville ikke hatt noe dedikert GPU-minne.
5. **GPU Engine-utnyttelse for prosessen** (`..._GPUEngine`, `UtilizationPercentage`, samme sampling): **median 83 %, snitt 83 %**, 227 av 235 prøver over 25 %. (Enkelte prøver rapporterer >100 % fordi Windows-telleren har flere engine-instanser per prosess; derfor oppgir jeg median/snitt og ikke «maks».)
6. **Minnefotavtrykket viser at vektene ligger i VRAM, ikke i RAM:** prosessens arbeidssett var 1,69 GB mens modellfilene er 3,55 GB — de kan ikke være i RAM alene. (CPU-prosent ble ikke samplet; A/B-kjøringen i punkt 7 er det direkte beviset på at GPU-en gjør jobben.)
7. **A/B mot CPU, samme tekst, samme seed (42), samme binære:**
   | | vegg-tid | lyd | RTF |
   |---|---|---|---|
   | GPU (Vulkan), første kall i fersk prosess | 5,28 s | 4,96 s | **1,064** |
   | GPU (Vulkan), varm prosess (benken) | 3,21 s | 4,96 s | **0,648** |
   | CPU (`--cpu`) | **35,18 s** | 4,96 s | **7,094** |
   → GPU er **6,7×** raskere enn CPU på et ferskt kall og **10,9×** raskere på et varmt kall.
8. **Nesten alt ligger på GPU, men ikke alt:** `token_embd.weight` er q8_0 og
   `done_getting_tensors: tensor 'token_embd.weight' (q8_0) ... cannot be used with preferred buffer type Vulkan_Host, using CPU instead`
   → 152,42 MiB (`CPU_Mapped model buffer size`) blir liggende i CPU-tilgjengelig minne. Det er en reell, liten begrensning i Vulkan-backenden for q8_0-embedding-tabeller, ikke en feil i målingen.

---

## 4. Måleoppsett

| | |
|---|---|
| Setninger | de 15 fra `demo/corpus-no.json` (samme som `samples/voxcpm2-b580`) |
| Parametre | `cfg=2.0`, `timesteps=10`, `seed=42`, `steps=200` (auto-avkortet etter tekstlengde), `temperature=1.0` — samme som originalen |
| RTF | vegg-tid / lydlengde, klokka starter rett før `generate()` |
| TTFA | tid fra `generate_streaming()` starter til første lydchunk i callbacken (modellen allerede lastet) |
| VRAM | `DedicatedUsage` summert for benk-prosessens PID-er i `GPUProcessMemory`, hvert ~0,5 s |
| RAM | `Get-Process <pid>.WorkingSet64`, hvert ~0,5 s |
| Original | `VoxCPM2` fra `openbmb/VoxCPM2` (snapshot `7936080b`), torch 2.15.0+xpu, `load_denoiser=False`, bf16 — kjørt **på samme maskin** med **samme sampler** (`pt_orig.py` + `run-pt-orig.ps1`) |
| Konkurranse om GPU | sampleren logger også *andre* prosessers dedikerte VRAM (`gpu_other_mb`), se §7.5 |

**Viktig om VRAM-tallet i den gamle `samples/voxcpm2-b580/results.json`:** der er `peak_gb` = `torch.xpu.max_memory_allocated()` (5,49 GB), altså **PyTorch-ens egen allokator**, ikke OS-dedikert GPU-minne. For å få et sammenlignbart tall målte jeg derfor **originalen på nytt** med samme OS-metode: **6 392 MB** dedikert (maks), og `torch.xpu.max_memory_allocated()` = 5,75 GB — de to ligger nær hverandre, så avviket mot 5,49 GB skyldes mest at den gamle kjøringen ikke inkluderte alt.

---

## 5. Resultater

### 5.1 Per setning — Q8 GGUF vs original bf16 (begge på B580)

Q8-tallene er fra den rene kjøringen (`q8-gpu4`, 191 s totalt, kun ~1,2 GB andre prosessers VRAM); bf16-tallene fra `samples/voxcpm2-b580/results.json`.

| # | id | bf16 gen | bf16 lyd | bf16 RTF | **Q8 gen** | **Q8 lyd** | **Q8 RTF** | **TTFA** |
|---|---|---|---|---|---|---|---|---|
| 01 | no01_hverdag | 11,96 s | 8,32 s | 1,437 | **4,36 s** | 6,72 s | **0,649** | 182 ms |
| 02 | no02_latter | 5,14 s | 3,20 s | 1,605 | **3,21 s** | 4,96 s | **0,648** | 187 ms |
| 03 | no03_humor | 10,19 s | 7,04 s | 1,448 | **5,58 s** | 8,64 s | **0,646** | 189 ms |
| 04 | no04_overraskelse | 8,53 s | 5,76 s | 1,480 | **3,71 s** | 5,76 s | **0,643** | 186 ms |
| 05 | no05_entusiasme | 10,48 s | 7,20 s | 1,456 | **5,42 s** | 8,16 s | **0,664** | 187 ms |
| 06 | no06_rolig | 7,98 s | 5,28 s | 1,511 | **4,65 s** | 7,20 s | **0,646** | 188 ms |
| 07 | no07_alvorlig | 15,01 s | 9,60 s | 1,563 | **7,42 s** | 11,20 s | **0,663** | 199 ms |
| 08 | no08_teknisk | 16,49 s | 11,84 s | 1,393 | **6,87 s** | 10,56 s | **0,651** | 186 ms |
| 09 | no09_navn | 11,66 s | 8,16 s | 1,429 | **5,74 s** | 8,96 s | **0,641** | 183 ms |
| 10 | no10_blandet | 16,21 s | 11,68 s | 1,388 | **8,34 s** | 12,80 s | **0,651** | 199 ms |
| 11 | no11_avbrytelse | 6,68 s | 3,52 s | 1,897 | **2,79 s** | 4,32 s | **0,645** | 196 ms |
| 12 | no12_lang | 28,48 s | 20,80 s | 1,369 | **11,60 s** | 17,12 s | **0,677** | 262 ms |
| 13 | no13_uttale | 11,42 s | 7,84 s | 1,457 | **4,61 s** | 7,20 s | **0,640** | 183 ms |
| 14 | no14_tall | 15,65 s | 11,04 s | 1,417 | **5,31 s** | 8,32 s | **0,638** | 185 ms |
| 15 | no15_sporsmal | 5,90 s | 3,68 s | 1,603 | **3,05 s** | 4,64 s | **0,658** | 190 ms |
| | **sum / median** | 181,8 s | 125,0 s | **1,456** | **82,7 s** | 126,6 s | **0,648** | **187 ms** |

- **Q8 RTF: median 0,648, min 0,638, maks 0,677.** Variasjonen er bare ±3 % mellom setninger — mot originalen, som svinger 1,369–1,897.
- Lydlengdene er nesten identiske totalt (126,6 s vs 125,0 s). Per setning varierer de (ratio 0,75–1,55) fordi samplingen ikke er identisk mellom bf16 og Q8 — det er forventet og ikke et kvalitetstegn i seg selv.
- **Streaming-RTF er 0,81**, altså tregere per lydsekund enn batch-dekoding (0,648), fordi AudioVAE da dekoder patch-for-patch med tilstand. TTFA er til gjengjeld 187 ms.

### 5.2 Nøkkeltall, side om side (samme maskin, samme metode)

| Måling | Original bf16 (torch 2.15 xpu) | **Q8 GGUF (Vulkan)** | Forhold |
|---|---|---|---|
| Modell på disk | 4,96 GB (`model.safetensors` 4,58 + `audiovae.pth` 0,38) | 3,55 GB GGUF | 0,72× |
| **VRAM, maks (OS-dedikert)** | **6 392 MB** | **5 786 MB** | **0,91×** |
| VRAM, median under kjøring | – | 4 879 MB | – |
| **RAM, maks (arbeidssett)** | **10 806 MB** | **1 692 MB** | **0,16×** |
| **RTF, median** | **1,456** | **0,648** | **0,45×** (2,2× raskere) |
| RTF, maks | 1,897 | 0,677 | 0,36× |
| RTF, min | 1,369 | 0,638 | 0,47× |
| **TTFA (streaming)** | 240 / 242 / 1 026 ms (3 setn.) | **187 ms median**, 262 ms maks (15 setn.) | ~0,8× |
| **Kaldstart** (første prosess i denne måleserien) | **73,2 s** (ny måling) · 48,2 s i den gamle `results.json` | **40,6 s** (tomt Vulkan-shader-cache) | 0,55× |
| **Varm start** (ny prosess, varme cacher) | **58,7 s** (2. kjøring) | **3,8 s** | **0,065×** (15× raskere) |
| Oppvarming (første generering) | 3,3–3,8 s | 1,2 s (varm) / 10,6 s (kald) | – |
| GPU-utnyttelse (median) | – (snitt 16,7 % over hele kjøringen inkl. 59 s lasting) | **83 %** | – |

Kaldstarten på 40,6 s for Q8 er **nesten bare Vulkan-pipeline-kompilering første gang** (Intel-driverens disk-cache var tom). Neste prosessoppstart lastet samme modell på 3,8 s. Det er en ærlig nyanse: på en fersk maskin er «første gang» ~40 s, deretter ~4 s.

### 5.3 Hva koster hva i Q8-kjøringen

| Komponent | Måling |
|---|---|
| BaseLM Q8_0 på GPU (`Vulkan0 model buffer`) | 1 491,6 MiB |
| KV-cache (n_ctx 32 768, F16) | 896,0 MiB |
| Compute-buffer (Vulkan0) | 147,5 MiB |
| Host-compute-buffer | 40,0 MiB |
| Token-embedding (q8_0, CPU-mappet) | 152,4 MiB |
| Acoustic F16 (LocEnc/LocDiT/AudioVAE) | ~1,8 GiB (i samme dedikerte VRAM-tall) |
| **Dedikert VRAM, maks målt** | **5 786 MB** |

**Merk:** KV-cachen er dimensjonert for 32 768 tokens fordi `voxcpm2-cli` ikke eksponerer `n_ctx`. En produksjonsserver bør sette f.eks. 4 096, som alene frigjør ~780 MB VRAM. Det er ikke gjort her (ville krevd en ekstra CLI-flagg/patcheendring).

---

## 6. Kvalitet

### 6.1 WER med nb-whisper-large (transformers, fp16, RTX 4080 lokalt)

Kjørt med `python tools\asr_wer.py --samples samples\voxcpm2-q8` (og samme på `samples\voxcpm2-b580` for et sammenlignbart bf16-tall på samme maskin).

| Korpus | n | WER | CER |
|---|---|---|---|
| Q8 GGUF, alle 15 | 15 | **10,66 %** | 7,21 % |
| bf16 B580, alle 15 (ny måling) | 15 | **8,90 %** | 6,17 % |
| Q8 GGUF, de 13 første (matcher den gamle 4080-baselinen) | 13 | **8,67 %** | – |
| bf16 B580, de 13 første | 13 | **8,21 %** | – |
| bf16 **RTX 4080**, de 13 første (`samples/voxcpm2/asr.json`) | 13 | **16,58 %** | 14,90 % |

Per setning:

| # | id | Q8 WER | bf16-B580 WER | differanse |
|---|---|---|---|---|
| 01 | no01_hverdag | 0 % | 0 % | 0 |
| 02 | no02_latter | 20,0 % | 13,3 % | +6,7 |
| 03 | no03_humor | 33,3 % | 40,0 % | −6,7 |
| 04 | no04_overraskelse | 21,1 % | 15,8 % | +5,3 |
| 05 | no05_entusiasme | 0 % | 4,2 % | −4,2 |
| 06 | no06_rolig | 0 % | 0 % | 0 |
| 07 | no07_alvorlig | 0 % | 3,5 % | −3,5 |
| 08 | no08_teknisk | 0 % | 3,2 % | −3,2 |
| 09 | no09_navn | 4,2 % | 0 % | +4,2 |
| 10 | no10_blandet | 25,8 % | 22,6 % | +3,2 |
| 11 | no11_avbrytelse | 0 % | 0 % | 0 |
| 12 | no12_lang | 0 % | 0 % | 0 |
| 13 | no13_uttale | 8,3 % | 4,2 % | +4,2 |
| 14 | no14_tall | 20,0 % | 4,0 % | **+16,0** |
| 15 | no15_sporsmal | 27,3 % | 22,7 % | +4,5 |

**Tolkning:**

- Forskjellen på **1,8 prosentpoeng** (10,66 % vs 8,90 %) over 15 setninger er på samme nivå som seed-/samplingsvariasjonen vi så i fase 1 (samme tekst og stemme kunne gi 0–87 % WER avhengig av seed og stemme). Med én kjøring per modell kan jeg ikke hevde at Q8 er *dårligere* — bare at den ikke er *bedre*, og at forskjellen er liten.
- Feilene er **de samme typene** i begge: egennavn/tall («ARCB85» / «ark B85» for «Arc B580», «Nicolai» for «Nikolai»), ett tilfelle av at hele første setning faller ut (no03), og «Lama TPP» for «llama.cpp». Det er modellens kjente svakheter i fase 1, ikke nye Q8-artefakter.
- **no14 (tall) er den ene reelle forverringen** (20 % vs 4 %): Q8 leste «12. desember» som «12.12.» og «1 249» som «1 kr 249». Det er numerisk/tekstnormalisering, ikke uttale — men det er verdt å merke seg.
- Bf16 på **4080** (16,58 %) er klart dårligere enn begge B580-kjøringene (8–9 %). Det er ikke Q8-effekten; det er kjøringen fra fase 1 som hadde en annen torch-versjon og en påfølgende patologisk langsom hale (RTF 6–9 på no10–no13). Den er derfor en svak baseline for kvalitet.

### 6.2 Hvor mye er egentlig 1,8 pp? (seed-varians)

For å anslå støyen kjørte jeg de **fem første setningene på nytt med `seed=7`** (samme modell, samme oppsett ellers):

| Kjøring | seed | WER no01–no05 |
|---|---|---|
| bf16 B580 | (PyTorch-standard, ikke låst) | **14,66 %** |
| Q8 GGUF | 42 | **14,88 %** |
| Q8 GGUF | 7 | **20,94 %** |

På disse fem setningene er Q8 og bf16 nesten identiske ved seed 42 (0,2 pp fra hverandre), mens **seedbytte innen Q8 flytter WER 6 pp**. Det bekrefter at 1,8 pp-forskjellen over 15 setninger er innenfor støyen, og at den ikke kan brukes som bevis for at Q8 er dårligere. Samtidig viser den at modellen — ikke kvantiseringen — er den store kvalitetsrisikoen: **seed-stabilitet må håndteres uansett format.**

Seed-7-kjøringen reproduserte for øvrig ytelsen: RTF 0,644–0,655, TTFA 184–202 ms, og lydene ligger i `samples/voxcpm2-q8/seed7/`.

### 6.3 Akustiske mål (du kan ikke lytte — jeg har heller ikke gjort det)

| Måling | Q8 | bf16 | Forhold |
|---|---|---|---|
| Total lydlengde, 15 setn. | 126,56 s | 124,96 s | 1,013× |
| Lydlengde per setning (snitt ratio) | 1,088 (min 0,754, maks 1,550) | 1,0 | – |
| RMS (snitt over setninger) | 0,0788 | 0,0759 | 1,04× |
| Peak (typisk) | 0,27–0,88 | 0,28–0,88 | likt |
| Samplerate | 48 000 Hz mono | 48 000 Hz mono | likt |

**Vurdering:** Q8 gir like mye lyd per setning (ingen systematisk avkortning eller uttværing), samme signalnivå, og WER innenfor 1,8 pp. Det som *kan* avvike er finstruktur (konsonanter, pust, prosodi) som verken WER eller RMS fanger. **Lytting gjenstår** — jeg har ikke hørt på filene, og kan derfor ikke si at de er hørbart like, bare at de målbare egenskapene er nær identiske.

### 6.4 Q4-advarselen fra `cstr`

`cstr/voxcpm2-GGUF` skriver i modellkortet at native **Q4 leste bare 8 av 22 kontrollklipp korrekt**, mot 22/22 for originalen/F16, og at Q4-gaten er avvist. Q8_0 er ikke nevnt i den feilen. **Vi har ikke testet Q4** og anbefaler det ikke. Vår Q8-kjøring (10,66 % WER, 0 % på 7 av 15 setninger) ser ikke ut til å ha den type kollaps.

### 6.5 Repeterbarhet

Samme seed (42) ga **bit-identiske WAV-filer** i to uavhengige kjøringer (15/15 filer hashet like, og RMS/peak/sample-antall identisk). Det betyr at WER-tallet hører til nøyaktig de leverte filene, og at kjøretiden er deterministisk for denne seeden.

---

## 7. Hva som feilet og hvordan det ble løst

### 7.1 Fork-en bygger ikke på Windows/MSVC
`llama-mmap.h` manglet `<string>`; `llama-moe-slot.cpp` brukte POSIX `iovec`/`preadv` uten Windows-definisjoner. Løst med to små, kommenterte rettelser (§2.3). Uten dem stopper bygget på `src/llama-mmap.cpp` og `src/llama-moe-slot.cpp`.

### 7.2 Første byggejobb døde av loggkonflikt
`cmake --build ... 2>&1 | Tee-Object -FilePath build.log` inne i en jobb som allerede redirectet stdout til samme `build.log` → `IOException` og ninja stoppet etter 6/195 mål. Løst ved å fjerne `Tee-Object` og la den ytre redirecten ta alt.

### 7.3 SSH til B580 er skjør under tung last
Flere `Error reading SSH protocol banner`, `Authentication timeout` og `EOFError` mens bygget/benken kjørte. Løst med korte, separate kommandoer, `--script`-filer (aldri innebygde kommandoer med anførselstegn), og **WMI-detachede jobber** (`Win32_Process.Create`) som overlever at SSH-økta detter.

### 7.4 Anførselstegn spises av lokal PowerShell
`python tools\rwin.py b580 "..."` mister doble anførselstegn på vei til native argv, så `-match "zonos3|voxcpm"` ble til `-match zonos3|voxcpm` og feilet. Løst ved å legge alle kommandoer med fnutter i `.ps1` og kjøre `--script`.

### 7.5 Delt GPU ga falske «modellproblemer»
Første fulle kjøring (`q8-gpu`) hadde **ett** ekstremt avvik: `no10_blandet` brukte 206 s (RTF 16,1) mens de andre lå på 0,65–0,74. Samtidig hadde en annen prosess (`llama-server`, 5,68 GB) og senere `llama-bench` (gemma-4-12b Q4, 4,87 GB) okkupert kortet. Da jeg kjørte **samme setning alene** på ledig GPU: **8,11 s for 12,16 s lyd = RTF 0,667**. Avviket var altså **VRAM-/compute-konkurranse**, ikke modellen. To senere fulle kjøringer (`q8-gpu2`, `q8-gpu3`) ble forkastet: WMI-telleren viste ~4,9 GB dedikert VRAM hos en annen prosess samtidig, og RTF ble ~1,5. Den rapporterte kjøringen (`q8-gpu4`) hadde bare ~1,2 GB andre prosesser (`gpu_other_median_mb` 1 199) og RTF 0,648. **Lærdom: på denne maskinen må GPU-konkurranse logges samtidig som man måler.**

### 7.6 To benk-instanser ved et uhell
En launcher skrevet med BOM ble tolket feil av PowerShell, men WMI-startet likevel jobben — og jeg startet den en gang til. To `voxcpm2-bench.exe` delte GPU-en (begge 4,86 GB VRAM) og halverte farten. Oppdaget via prosesslista, drept, og kjørt på nytt med sjekk at `bench_procs=1`.

### 7.7 PyTorch-sampleren traff feil PID
`Start-Process -PassThru` på venv-`python.exe` ga en PID som ikke var den som faktisk lastet modellen → VRAM ble rapportert som 0. Løst ved å sample den største `python.exe`-prosessen i stedet. Da kom 6 392 MB.

### 7.8 Windows GPU-telleren kan rapportere >100 %
`GPUEngine.UtilizationPercentage` ga enkeltprøver på 175–275 %. Det er flere engine-instanser per prosess, ikke en målefeil i prosessen vår. Rapporterer derfor median/snitt (83 %) og andel prøver over 25 % (227/235), ikke «maks».

### 7.9 `llama-tts-server` finnes ikke i denne commiten
Modellkortet viser en OpenAI-kompatibel TTS-server; i `d364fca` finnes ikke målet. Derfor egen harness for TTFA/RTF i stedet for HTTP-streaming. (En HTTP-server ville også lagt til TCP-latens som ikke er relevant for lokal demo.)

### 7.10 BOM i TSV-en ødela filnavnet på første setning
`Set-Content -Encoding UTF8` i Windows PowerShell 5.1 skriver BOM. Da `texts-no5.tsv` ble lest, ble BOM-en en del av første `id`, så WAV-en het `\ufeffno01_hverdag.wav` og falt ut av WER-kjøringen (ASR-skriptet matcher mot korpus-id-ene). Løst ved å skrive TSV-en med Python (uten BOM) og ved å rename fila i den ene kjøringen. Selve teksten var intakt, så RTF/TTFA-tallene var gyldige.

---

## 8. Begrensninger og hva som gjenstår

1. **Ingen lytting.** WER, RMS og varighet er målt; en morsmålstalende bør høre 3–4 av parene (Q8 vs bf16) før vi sier «hørbart lik».
2. **Én kjøring per modell for hele WER-settet.** Jeg tok én ekstra kjøring med `seed=7` på de fem første setningene (§6.2) og så 6 pp spredning; for et robust kvalitetssvar bør alle 15 kjøres med 2–3 seeds per modell.
3. **CrispASR-varianten er ikke prøvd.** Valget er dokumentert i §1, men det er ikke bevist at den er dårligere — bare at llama.cpp-omni var enklere å få opp i dette miljøet.
4. **VRAM kan senkes ~0,8 GB** ved å sette `n_ctx` til 4 096 i stedet for 32 768 (CLI-en eksponerer det ikke; krever en liten endring).
5. **Streaming-RTF 0,81** er 25 % tregere enn batch (0,648). Hvis demoen skal strømme lang tekst, bør man bruke streaming bare for tidlig lyd og ellers batch.
6. **Kun én klient.** Samtidighet, p95 under last og minnelekkasje over tid er ikke testet.
7. **Delt maskin.** Kjøretiden er følsom for andre GPU-jobber; en tjeneste må enten reservere GPU eller måle under kontrollert last.
8. **Ingen KV-cache-gjenbruk mellom kall** (hver `generate()` prefill-er på nytt). For korte replikker er det greit; for en samtale med fast systemprompt kunne det spart tid.

---

## 9. Filer og reproduserbare kommandoer

### Levert

```
samples/voxcpm2-q8/
  no01_hverdag.wav … no15_sporsmal.wav   # Q8_0 GGUF, 48 kHz float32, seed 42
  results.json                           # alle målinger + metode
  asr.json                               # WER/CER per setning (nb-whisper-large)
  audio-compare.json                     # varighet/RMS/peak mot bf16
  gpu-samples.csv                        # VRAM/RAM/GPU-% hvert 0,5 s
  bench.log                              # JSONL fra harness (init/utt/stream)
  cli-gpu-vs-cpu.log                     # A/B GPU mot CPU, samme setning
  pt-orig-bf16.log                       # original bf16, samme OS-metode
  seed7/                                 # no01–no05 kjørt med seed 7 (+ asr.json)
  asr-seed7-no01-05.json                 # WER for seed 7
demo/voxcpm-q8/                          # lyttbar kopi: WAV-er + results + asr + README
research/08-voxcpm2-q8-gguf.md           # dette dokumentet
```

### Minimale kommandoer

```powershell
# 1) miljø (MSVC + Vulkan)
$env:PATH = "C:\VulkanSDK\1.4.363.0\Bin;" + $env:PATH
$env:VULKAN_SDK = 'C:\VulkanSDK\1.4.363.0'
cmd /c '"C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat" >nul 2>&1 && set' |
  ForEach-Object { if ($_ -match '^([^=]+)=(.*)$') { Set-Item -Path ("env:" + $matches[1]) -Value $matches[2] } }

# 2) bygg
cmake -S F:\nimay\voxcpm-gguf\src\llama.cpp-omni -B F:\nimay\voxcpm-gguf\build-vulkan `
      -G Ninja -DCMAKE_BUILD_TYPE=Release -DGGML_VULKAN=ON -DLLAMA_CURL=OFF -DLLAMA_BUILD_TESTS=OFF
cmake --build F:\nimay\voxcpm-gguf\build-vulkan -j 16 --target voxcpm2-cli voxcpm2-bench

# 3) én setning (DLL-ene ligger i bin\, må på PATH)
$env:PATH = "F:\nimay\voxcpm-gguf\build-vulkan\bin;" + $env:PATH
F:\nimay\voxcpm-gguf\build-vulkan\bin\voxcpm2-cli.exe `
  -t "Hei! Klarte du faktisk å få hele greia til å kjøre på Arc B580?" `
  -o F:\nimay\voxcpm-gguf\out\hei.wav --seed 42 `
  F:\nimay\voxcpm-gguf\models\VoxCPM2-BaseLM-Q8_0.gguf `
  F:\nimay\voxcpm-gguf\models\VoxCPM2-Acoustic-F16.gguf

# 4) full benk (15 setninger, GPU + VRAM/RAM/GPU-% sampling)
python tools\rwin.py b580 --script <launcher som kjører tools\run-bench.ps1 -Mode gpu -Tag q8-gpu4>

# 5) WER lokalt (4080)
python tools\asr_wer.py --samples samples\voxcpm2-q8
```

### Hvordan tallene ble målt

| Fil | Gjør |
|---|---|
| `tools/voxcpm-gguf/voxcpm2_bench.cpp` | harness: init-tid, oppvarming, RTF per setning, streaming-TTFA, 32-bit float-WAV (legges i `tools/omni/voxcpm2/` og bygges med `bench-append.cmake`-målet) |
| `tools/voxcpm-gguf/run-bench.ps1` | starter harness, sampler VRAM (dedikert, per PID), andre prosessers VRAM, RAM-arbeidssett og GPU-engine-% hvert 0,5 s, skriver `summary.json` + `samples.csv` |
| `tools/voxcpm-gguf/cli-compare.ps1` | GPU mot CPU på samme setning/seed (`voxcpm2-cli --cpu`) |
| `tools/voxcpm-gguf/pt_orig.py` + `run-pt-orig.ps1` | originalen (bf16, torch xpu) med **samme** OS-nivå VRAM/RAM-måling |
| `tools/voxcpm-gguf/gguf_info.py` | verifiserer `general.file_type` og tensor-typer i GGUF-fila |
| `tools/voxcpm-gguf/analyze.py` | leser JSONL + CSV → `samples/voxcpm2-q8/results.json` |
| `tools/voxcpm-gguf/audio_compare.py` | varighet/RMS/peak Q8 mot bf16 |

(Kopiene i `tools/voxcpm-gguf/` er de samme som ble kjørt fra `F:\nimay\voxcpm-gguf\tools\` på B580 og fra `.cache\voxcpm-gguf\` lokalt.)
