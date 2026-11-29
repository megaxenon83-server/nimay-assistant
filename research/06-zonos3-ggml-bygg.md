# 06 — ZONOS3-Mini på ggml/Vulkan (Intel Arc B580)

**Prosjekt:** Nimay, fase 1B, oppgave 1
**Maskin:** `DESKTOP-O016JMG` — Windows 11, Intel Core i7-11700K, Intel Arc B580 12 GB (driver 32.0.101.8974), 3,6 TB ledig på `F:`
**Kilde:** <https://github.com/Zyphra/ZONOS3-Mini> @ `a50e1411` (2026-11-17), ggml-submodul @ `a05c9922`, `zyphra-textnorm` @ `170c571e`
**Dato:** 2026-11-28/29
**Arbeidsmappe:** `F:\nimay\zonos3` (modeller i `servers\ggml\gguf`, bygg i `servers\ggml\build-vulkan`)

---

## 0. Kort oppsummering

| Spørsmål | Svar |
|---|---|
| Bygget `servers/ggml`? | **Ja** — 442 mål, 333,5 s, Release + Ninja |
| Bruker den Vulkan/Arc B580? | **Ja** — `zonos3: backend = Vulkan0 \| Intel(R) Arc(TM) B580 Graphics`, 2,2 GB VRAM i bruk, 53–83 % GPU-utnyttelse under generering |
| Falt den tilbake til CPU? | **Nei** |
| Norsk i API-et? | **Ja** — `language: "no"` er en av 43 støttede koder ( `nb` avvises med 400) |
| Hvordan låter norsk? | **Godt med norsk referansestemme** (kloning: WER 0–22 % på fire av fem setninger, snitt 8,4–11,2 %, stemmelikhet cos 0,77–0,83), brukbart med tysk standardstemme (13,8 %), **ødelagt med engelsk referansestemme** (49,5 %). Se §7 og §12 |
| Kan den bli Nimays stemme? | **Ja, lovende** — 8–13× sanntid *med* kloning på, mot ~1× sanntid for VoxCPM2-pipelinen som lagde referansestemmene (§12.5) |
| Fart | TTFA 36–46 ms (35 ms med registrert stemme), RTF 0,059–0,075 (**13–17× sanntid**), 14,5× sanntid over 66–81 sammenhengende kall |
| Produksjonsklart? | **Nei** — se §10, men §12 fjerner den største kvalitetsblokkeringen |

Alle WAV-filer, `results.json`, `asr-no.json`, `speakers.json`, `capabilities.json`, oppstartslogg og GPU-målinger ligger i `samples/zonos3-ggml/`.

---

## 1. Hva som fantes på maskinen fra før

Oppgaven antok at Vulkan SDK måtte installeres. **Det trengtes ikke** — SDK-et lå allerede der:

| Verktøy | Status før | Versjon | Merknad |
|---|---|---|---|
| Vulkan SDK | **fantes** | 1.4.363.0 (`C:\VulkanSDK\1.4.363.0`) | `glslc` = shaderc v2026.4, `glslangValidator`, `vulkan-1.lib`, headers |
| Vulkan-driver | fantes | 101.8974 | `vulkaninfo`: Arc B580 = `PHYSICAL_DEVICE_TYPE_DISCRETE_GPU`, apiVersion 1.4.356 |
| Visual Studio 2022 Community | fantes | 17.14.37710, cl 14.44.35229 | MSVC x64 + Windows SDK 10.0.26100 |
| Python | fantes | 3.11.9 | |
| git / node | fantes | 2.55.0 / v24.20.0 | |
| CMake, Ninja | **manglet** | 4.4.5 / 1.13.2 | `python -m pip install cmake ninja` (7,6 s) |
| Rust | **manglet** | 1.100.1 (2026-11-25) | `rustup-init.exe -y --default-toolchain stable --profile minimal --no-modify-path` (20,8 s) |

CUDA/oneAPI er ikke relevant og ble ikke installert. Ingenting ble installert på `C:` utover pip-pakkene og rustup (begge var eksplisitt foreskrevet i oppgaven).

---

## 2. Kildekode

```powershell
cd F:\nimay
git clone --depth 1 --recurse-submodules --shallow-submodules `
  https://github.com/Zyphra/ZONOS3-Mini.git F:\nimay\zonos3
```

Grunt klone for å spare båndbredde. Alle tre submodulene kom med: `servers/ggml/ggml`, `third_party/zyphra-textnorm`, `third_party/fusealign-multilingual` (sistnevnte hadde selv en nestet `ggml/ggml`).

`servers/ggml/README.md` ble lest før bygging. Den sier:

- bygg: `cmake -B build -DCMAKE_BUILD_TYPE=Release` + `cmake --build`
- **Vulkan er ikke en dokumentert/validert konfigurasjon**: «Metal, Vulkan, and Windows builds depend on the installed toolchain and backend operators»
- tekstnormalisering er en Rust-staticlib som CMake bygger med `cargo` (derfor Rust-kravet)
- standardmodellene er `gguf/backbone-ptq.gguf`, `gguf/zac-keep2.gguf`, `gguf/spk-encoder.gguf` — **ikke** hele `gguf/*` (9,3 GB, hvorav `zac.gguf` alene er den største)

---

## 3. Bygget

### 3.1 Kommandoene som faktisk virket

```powershell
# 1) MSVC-miljøet inn i økta (cl.exe er ikke på PATH fra før)
cmd /c '"C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat" >nul 2>&1 && set' |
  ForEach-Object { if ($_ -match '^([^=]+)=(.*)$') { Set-Item -Path ("env:" + $matches[1]) -Value $matches[2] } }

# 2) Rust + Vulkan SDK på PATH
$env:PATH = "$env:USERPROFILE\.cargo\bin;C:\VulkanSDK\1.4.363.0\Bin;" + $env:PATH
$env:VULKAN_SDK = 'C:\VulkanSDK\1.4.363.0'

# 3) konfigurer + bygg
cmake -S F:\nimay\zonos3\servers\ggml -B F:\nimay\zonos3\servers\ggml\build-vulkan `
      -G Ninja -DCMAKE_BUILD_TYPE=Release -DGGML_VULKAN=ON
cmake --build F:\nimay\zonos3\servers\ggml\build-vulkan -j 16
```

`GGML_VULKAN=ON` er ggmls egen option (ikke en ZONOS3-spesifikk en). CMake fant alt den trengte:

```
-- Found Vulkan: C:/VulkanSDK/1.4.363.0/Lib/vulkan-1.lib (found version "1.4.363")
   found components: glslc glslangValidator
-- Vulkan found
-- GL_KHR_cooperative_matrix supported by glslc
-- GL_NV_cooperative_matrix2 supported by glslc
-- GL_EXT_integer_dot_product supported by glslc
-- GL_EXT_bfloat16 supported by glslc
-- Including Vulkan backend
```

### 3.2 Resultat

| | |
|---|---|
| Mål | 442 |
| Tid | **333,5 s** (Rust-bygget av tekstnormaliseringen dominerer — grammatikkene kompileres i `--release`) |
| Byggmappe | 647 MB |
| Binære | `zonos3-server.exe`, `zonos3-cli.exe` + 15 hjelpeverktøy |
| Backend-DLL-er | `build-vulkan\bin\ggml.dll`, `ggml-base.dll`, `ggml-cpu.dll`, **`ggml-vulkan.dll` (41,5 MB)** |
| Advarsler | bare MSVC-advarsler (`C4003`, `C4319`) i `ggml-vulkan.cpp` — ingen feil |

### 3.3 Tester

`ctest --test-dir build-vulkan` → **21/23**.

De to «feilene» er ikke modellfeil, men Windows-portabilitet i testoppsettet:

- `tokenizer` og `evaluation-tools` er bash-skript. CMake/ctest valgte `C:\Users\Megaxenon\AppData\Local\Microsoft\WindowsApps\bash.exe` = **WSL-aliaset**, som ikke ser `F:\` og som lar `python3` peke på Microsoft Store-stubben (`set -o pipefail: invalid option name`, exit 49).
- Kjørt manuelt med Git sin bash, riktig `python` på PATH, `build-vulkan\bin` på PATH og Windows-stil `TMPDIR`:
  - `tests/tokenizer.sh` → **8/8 cases match, exit 0**
  - `tests/evaluation-tools.sh` → **«Evaluation tool integration passed.», exit 0** (KLD-selvsjekk: `KLD: mean=0.000000`, top-1 100 %)
- Altså **23/23 grønne** når miljøet er riktig. Logg: `samples/zonos3-ggml/ctest-full.log`.

---

## 4. GGUF-vektene

`huggingface_hub` 2.5.0 har fjernet `huggingface_hub.commands.huggingface_cli`, så `hf download`-modulen finnes ikke lenger. Brukte i stedet Python-API-et `hf_hub_download` i et eget venv (`F:\nimay\tools\venv-hf`), med `HF_HOME=F:\nimay\hf`:

| Fil | Størrelse | Tid |
|---|---|---|
| `gguf/backbone-ptq.gguf` (Q4_0-eksperter / Q8_0-mixere) | 663,2 MB | 15,6 s |
| `gguf/zac-keep2.gguf` (iSTFT-dekoder, `keep2_plain`) | 452,3 MB | 16,1 s |
| `gguf/spk-encoder.gguf` (høyttaler-embedding) | 45,4 MB | 5,8 s |
| **Sum** | **1,161 GB** | **37,5 s** |

Bevisst ikke lastet: `zac.gguf` (full-size dekoder), `zac-encoder.gguf` + `ssl-teacher.gguf` (råreferanse-kloning), `steer.gguf`, `backbone-ptq-edit.gguf` + `gguf/edit/*` — ingen av dem trengs for TTS med forhåndslagret høyttaler-embedding.

---

## 5. Oppstart og verifisering av Vulkan

### 5.1 Oppstart

```powershell
$env:PATH = "F:\nimay\zonos3\servers\ggml\build-vulkan\bin;$env:PATH"   # ← se §9, felle 1
F:\nimay\zonos3\servers\ggml\build-vulkan\zonos3-server.exe `
  F:\nimay\zonos3\servers\ggml\gguf\backbone-ptq.gguf `
  --gpu --port 1919 `
  --tts-default-voices-dir F:\nimay\zonos3\assets\default_voices
```

`--gpu` er **påkrevd** på Windows: uten den velger serveren CPU (den velger bare GPU automatisk på Apple Silicon).

Oppstartsloggen (full i `samples/zonos3-ggml/server-startup.log`):

```
zonos3-server: using zac-keep2.gguf found next to model: ...\gguf/zac-keep2.gguf
ggml_vulkan: Found 1 Vulkan devices:
ggml_vulkan: 0 = Intel(R) Arc(TM) B580 Graphics (Intel Corporation) | uma: 0 | fp16: 1 |
              bf16: 0 | fp4: 0 | warp size: 32 | shared memory: 49152 | int dot: 1 |
              matrix cores: KHR_coopmat
zonos3: backend = Vulkan0 | Intel(R) Arc(TM) B580 Graphics; loaded 190 tensors, 0.58 GiB
zac: loaded 225 mossdual_istft tensors on GPU (10 MOSS layers, head keep2_plain)
zonos3-server: backbone warmup (4 ladder widths) in 7216 ms
zonos3-server: backbone=...\backbone-ptq.gguf decoders=[keep2_plain=...\zac-keep2.gguf]
              spk-encoder=...\spk-encoder.gguf ... backend=GPU batch=8 zac-threads=4
zonos3-server: listening on http://127.0.0.1:1919
```

Oppstartstid til «listening» på den første, kalde kjøringen: **≈ 9 s**, hvorav 7,2 s er modell-warmup. En ny oppstart med varme caches svarte `/v2/health` etter **2,9 s**.

### 5.2 Slik verifiserte jeg at GPU-en faktisk gjør jobben (7 uavhengige bevis)

1. **ggml enumererer Vulkan-enheten** ved oppstart, med navn, `uma: 0` (ikke unified memory), `fp16: 1`, `int dot: 1`, `matrix cores: KHR_coopmat`. Ingen tilsvarende linje finnes på en CPU-only bygg.
2. **`zonos3: backend = Vulkan0 | Intel(R) Arc(TM) B580 Graphics`** — serverens egen utvalgslinje (`src/backend-device.h` velger `GGML_BACKEND_DEVICE_TYPE_GPU` og faller tilbake til CPU bare hvis ingen GPU finnes).
3. **`zac: loaded 225 mossdual_istft tensors on GPU`** — også dekoderen ligger på GPU.
4. **GPU Engine-teller for serverprosessen** (WMI `Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine`, 340 instanser, samplet hvert 0,5 s under 30 s sammenhengende generering): **min 53 %, snitt 67,8 %, maks 83 %** — og **0 %** i samme måleserie når serveren var idle.
5. **CPU for samme prosess** i samme vindu: **snitt 12 %, maks 15 %** av alle kjerner. En CPU-inferens ville ligget på 100 %.
6. **Dedikert VRAM** for prosessen: **2 195 MB** (GPUProcessMemory). Modellen kan ikke ligge der uten å kjøre på GPU.
7. **Sammenligning med en `--cpu`-server på port 1920, samme tekst, samme stemme, samme seed:**

| | Vegg-tid | Lyd | RTF |
|---|---|---|---|
| Vulkan (`--gpu`) | 512 ms / 548 ms | 4,80 s / 5,07 s | 0,107 / 0,108 |
| CPU (`--cpu`) | 2 335 ms / 2 802 ms | 4,47 s / 5,47 s | 0,523 / 0,513 |

→ **4,6× raskere** på samme input. (Lydlengdene avviker litt fordi fp16 på GPU og CPU-beregning ikke gir bit-identisk sampling — det er forventet, og betyr at Vulkan ikke er numerisk identisk med CPU.)

I tillegg: `zonos3-cli.exe ... --gpu` skriver nøyaktig samme `backend = Vulkan0`-linje, så begge inngangene bruker Vulkan.

---

## 6. Målinger per setning

**Oppsett:** `POST /v2/generate`, `language: "no"`, `seed: 1`, stemme `AmericanFemale` (`default_853b30a7338f306e`, `speaker_mode: "embedding"`), `stream: true`, `format: "pcm"` (float32, 44,1 kHz mono). Klokka starter **før** forespørselen skrives, så TTFA og totaltiden inkluderer prompt-behandling, første dekode og lokal HTTP.

| # | Setning | TTFA | Total | Lyd | RTF | ×sanntid |
|---|---|---|---|---|---|---|
| 01 | «Hei! Jeg heter Nimay, og jeg snakker norsk. Nå skal vi se om dette fungerer.» | **39,6 ms** | 457,6 ms | 7,00 s | **0,065** | 15,3× |
| 02 | «Haha, nei, det der hadde jeg virkelig ikke forventet!» | 45,8 ms | 380,9 ms | 5,07 s | 0,075 | 13,3× |
| 03 | «Oi! Klarte du faktisk å få hele greia til å kjøre på Arc B580? Det var jo skikkelig kult.» | 36,0 ms | 572,9 ms | 9,67 s | 0,059 | 16,9× |
| 04 | «Vent litt, mente du at du skulle handle før du dro hjem, eller etterpå?» | 35,8 ms | 436,8 ms | 7,00 s | 0,062 | 16,0× |
| 05 | «Motet er fredag 12. desember klokka 14.30. Det koster 1 249 kroner.» | 39,2 ms | 600,2 ms | 9,87 s | 0,061 | 16,4× |

- **TTFA** = tid til første lydpakke (sanntidsstrømming, `stream: true`). 36–46 ms er i praksis umiddelbart.
- **Total** = til siste lydbyte er mottatt, inkludert dekoding av hale og flush ved EOS.
- **RTF** = vegg-tid / lydlengde. **0,059–0,075 → 13–17× sanntid.**
- Server-side WAV (`stream: false`, `format: "wav"`): **676,8 ms for 7,00 s, RTF 0,097** — litt høyere fordi hele svaret må være ferdig før første byte sendes.
- **Vedvarende last:** 66 kall / 364,5 s lyd på 25,2 s → **14,48× sanntid**; 81 kall / 446,5 s på 30,9 s → **14,45×**. Altså stabilt, ikke bare en varm enkeltmåling.
- **CLI** (`zonos3-cli --gpu`, én setning): 82 dekodesteg på 1,36 s = 60,3 frames/s (RTF 0,249 for backbonen), dekoder 1,32 s for 5,00 s lyd (RTF 0,264), totalt 7,6 s inkludert modellasting. CLI er merkbart tregere enn serveren fordi serveren kjører `batch=8` og 4 parallelle dekoder-lanes; CLI kjører enkeltstrøm.

---

## 7. Hvordan norsk faktisk låter

### 7.1 Språkstøtte i API-et

`model/src/zonos3/registries/languages.json` har `{"code": "no", "label": "Norwegian", "nemo": "nb", "lexicon": "nob", "speech": "no"}` — altså **`no`**, ikke `nb`. `GET /v2/capabilities` lister 44 koder inkludert `no`.

`nb` avvises eksplisitt:

```
HTTP 400 {"detail":"Unsupported language code: 'nb'. Supported: en_us, en_gb, fr_fr,
de, es, it, pt_br, ja, cmn, ko, ar, bn, bg, cs, da, nl, fi, ka, el, gu, he, hi, hu,
id, kn, ms, ml, mr, no, or, pl, pa, ro, ru, sk, sv, tl, ta, te, th, tr, uk, ur, vi."}
```

Merk: `language` er i praksis **tekstnormaliseringsspråket**. Den akustiske modellen får ikke noe språkflagg utover teksten — derfor blir referansestemmen så viktig (§7.3). CLI-en har ingen `--language`-flagg i det hele tatt; bare HTTP-API-et har det.

### 7.2 Tekstnormalisering virker

Setning 05 ble realisert som «…fredag **tolvte** desember klokka **fjorten tretti**… Det koster **tusen to hundre og førtini** kroner» (ASR). Altså: dato, klokkeslett og beløp ble verbalisert riktig på norsk. Eneste avvik: «ett» foran «tusen» falt bort. Det betyr at WER målt mot den rå teksten («12.», «14.30», «1 249») er meningsløs for denne setningen — den er derfor også scorert mot den verbaliserte formen.

### 7.3 Målt forståelighet (nb-whisper-large, WER)

Transkribert med `NbAiLab/nb-whisper-large` (transformers, fp16, RTX 4080 lokalt) og scoringskriptet i `samples/zonos3-ggml/asr-no.json` / `asr-variants.json`.

| # | AmericanFemale (standardstemme) | WER | German voice («Liesel de F 1») | WER |
|---|---|---|---|---|
| 01 | «Hei, Jeg heter Nimai. Oh yes, snakker norsk. Fiks. Do.» | 67 % | «Hei, jeg heter Nimay, og jeg snakker norsk. Nå skal vi se om dette fungerer.» | **0 %** |
| 02 | «Nei, det der hadde jeg virkelig ikke forventet.» | 11 % | «Ha-ha, nei, DD, hadde jeg virkelig ikke forventet.» | 44 % |
| 03 | «Oi, klattedue faktisk frøy, aigria til lakker, arkb 500 og oddie. It's entall.» | 84 % | «Oi, klarte du faktisk å få hele greia til å kjøre på Agby 580? Det var jo skikkelig kult!» | **11 %** |
| 04 | «Vent litt, mente du, at du skulle handle for you to dra hjem el etterpå.» | 36 % | «Vent litt, mente du at du skulle handle før du dro hjem, eller etterpå?» | **0 %** |
| 05 | «Moteer Fredag, tolvte desember klokka fjorten tretti Dei koster tusen til hundre og fjortini kroner.» | 85 % (35 % mot verbalisert ref) | «Motet er fredag tolvte desember klokka fjorten tretti. Det koster tusen to hundre og førtini kroner.» | 62 % (**5,9 %** mot verbalisert ref) |
| | **snitt** | **56,5 %** | **snitt** | **23,3 %** (13,7 % uten tallsetningen) |

**Hovedfunn: aksenten følger referansestemmen, ikke språkkoden.** Samme tekst, samme seed, bare byttet referansestemme:

| Variant (setning 01 eller 03) | WER |
|---|---|
| 01, AmericanFemale, seed 1 | 67 % |
| 01, AmericanFemale, seed 2 | 87 % |
| 01, AmericanFemale, seed 3 | 53 % |
| 01, AmericanFemale, `temperature: 0.4` | 73 % |
| 01, **tysk stemme (Liesel de F 1)** | **0 %** |
| 03, AmericanFemale | 84 % |
| 03, AmericanMale | 68 % |
| 03, BritishFemale | 74 % |
| 03, AmericanFemale, `temperature: 0.4` | 89 % |
| 03, tyske stemmer | 11 % |

Tolkning:

- Med en **engelsk** referansestemme får norsk engelsk fonologi. Enkelte korte, «engelskklingende» setninger treffer (02: 11 %), men lengre setninger mister innhold («Oh yes» for «og jeg», «Fiks. Do.» for «Nå skal vi se om dette fungerer»). ASR-en glir over i engelsk («It's entall»).
- Med en **tysk** referansestemme blir norsk nesten feilfritt på 3 av 5 setninger (0 %, 0 %, 11 %). Tysk ligger nært norsk fonologisk, og modellen har tydeligvis lært flerspråklighet som «kondisjoneres» av stemmen.
- **Temperatur hjelper ikke** (0,4 gjorde det verre), men **seed-variansen er stor** (0 → 87 % for samme tekst og stemme). Kvaliteten er altså ikke bare stemmeavhengig, men også ustabil.
- Svakeste punkt: **tekniske tokens** som «Arc B580» og «Nimay» — ASR hører «Agby 580», «arcb 500», «Nimai». Det er delvis ASR-ens skyld, men også et tegn på at modellen ikke har norsk uttale for slikt.
- **Oppfølging:** samme fem setninger ble senere kjørt med norske referansestemmer klonet inn — se §12. Der faller WER til 0–22 % (snitt 8,4–11,2 %) og stemmelikheten er cos 0,77–0,83.
- **Forbehold:** WER er målt med en ASR-modell på syntetisk tale fra en ikke-norsk stemme. Det er en streng test (ASR-en er trent på ekte norsk read speech), men den kan straffe uttale som en nordmann ville oppfattet som grei. Ingen morsmålstalende har lyttet i denne omgangen.

---

## 8. Sammenligning: hva koster hva

| Komponent | Måling |
|---|---|
| Modell-warmup ved første (kalde) oppstart | 7,2 s (4 ladder-bredder) → ca. 9 s til «listening» |
| Oppstart med varme caches | 2,9 s til `/v2/health` |
| Ende-til-ende, server (batch 8) | ~230 kodekframes/s (105 frames / 457 ms for setning 01, inkl. dekoding) |
| Backbone-dekoding, CLI (batch 1) | 60,3 frames/s (82 steg på 1,36 s) |
| Dekoder (zac) i CLI | 1,32 s for 5,00 s lyd = RTF 0,264 |
| Dekoder, de 4 første warmup-kallene | 1,90 s for 1,53 s lyd = **RTF 1,24** — bare oppvarming, ikke representativt |
| VRAM | 2 195 MB dedikert |
| RAM (arbeidssett) | 257 MB |
| Serverens CPU-bruk under last | 12 % av alle kjerner |

---

## 9. Feil underveis og hvordan de ble løst

| # | Symptom | Årsak | Løsning |
|---|---|---|---|
| 1 | `zonos3-server.exe` døde umiddelbart med **exit `-1073741515` (`0xC0000135` STATUS_DLL_NOT_FOUND)** — ingen feilmelding | ggml bygges med **dynamiske backender**: `ggml.dll`, `ggml-base.dll`, `ggml-cpu.dll`, `ggml-vulkan.dll` ligger i `build-vulkan\bin`, ikke ved siden av .exe | `$env:PATH = "...\build-vulkan\bin;$env:PATH"` før oppstart. `dumpbin /dependents` viste hvilke DLL-er som manglet |
| 2 | `git clone ...` rapporterte exit 1, men klonet fint | `$env:GIT_TERMINAL_PROMPT=0` i en inline PowerShell-kommando: `$env:` ble spist av lokal PowerShell | Skriv alt med `$` i en `.ps1` og kjør med `--script` |
| 3 | `--wmi` fantes ikke i `tools/rwin.py` | Verktøyet har `--detach`, ikke `--wmi` | Brukte `--detach` |
| 4 | `hf download` → `ModuleNotFoundError: No module named 'huggingface_hub.commands'` | `huggingface_hub` 2.5.0 har fjernet CLI-modulen | `hf_hub_download(...)` fra Python-API-et |
| 5 | Byggeskriptet feilet med `Missing ')' in method call` og kjørte ingenting | `[math]::Round(sw.Elapsed...)` manglet `$` foran `sw` | Rettet til `$sw` |
| 6 | Buffert WAV-måling viste **0,5 ms for 7 s lyd** | Klokka startet etter at `urlopen()` returnerte — for `stream: false` kommer headerne først når hele svaret er generert | Flyttet `t0` til før forespørselen; verifiserte med ferske tekster (585 ms / 5,67 s) |
| 7 | GPU-telleren viste bare 0 % | `Get-Counter '\GPU Engine(*)'` bruker ~2,2 s per sample, og to samtidige samplere skrev i samme CSV med ulikt format | Én sampler med WMI-klassen `Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine` (0,5 s/sample, 340 instanser, filtrert på pid) |
| 8 | `ctest` 21/23: `set: pipefail: invalid option name`, `Python was not found` | ctest valgte **WSL-bash-aliaset** (`WindowsApps\bash.exe`), som ikke ser `F:\`; `python3` traff Microsoft Store-stubben (exit 49) | Kjørte testene med Git-bash, Windows-stil `TMPDIR`, `build-vulkan\bin` og ekte `python` på PATH → 23/23 |
| 9 | Norsk med standardstemmen var delvis uforståelig | Referansestemmen er amerikansk engelsk | Brukte tysk referansestemme → WER 0–11 % på 3 av 5 setninger |

Ikke løst / ikke prøvd: ingen. Vulkan-bygget gikk på første reelle forsøk (etter at miljøet var satt opp). Det var aldri nødvendig å falle tilbake til CPU-varianten.

---

## 10. Hva som gjenstår før dette kan kalles produksjonsklart

**Kvalitet (viktigst)**

1. **Norsk referansestemme — løst i §12.** Kloning med `kvinne_varm` / `mann_dyp` ga WER 0–22 % (snitt 8,4–11,2 % på fire setninger) og stemmelikhet cos 0,77–0,83. Det som gjenstår er å gjøre dem til faste standardstemmer (lagre `*.embedding.npy` ved siden av WAV-en og peke `--tts-default-voices-dir` dit) og få en morsmålstalende til å lytte.
2. **LACI for norsk.** `assets/laci_heads/zonos3_mini_heads_no.json` finnes, men ble ikke aktivert. LACI er repoets eget vern mot hoppet over tekst, hallusinert lyd og tidlig EOS — og vi *ser* nettopp de feilene (setning 01 mistet hele siste setning). Dette er den største enkeltforbedringen og er uutprøvd her.
3. **Seed-/stabilitetsstrategi.** Samme tekst ga WER 0–87 % avhengig av seed. Produksjon trenger enten fast seed per setning, eller en kvalitetsgate (f.eks. ASR-runde + retry).
4. **Uttale av egennavn/tall.** «Nimay», «Arc B580» og «ett tusen» er svake punkter. Bør løses med fonem-tokens eller tekstnormalisering, ikke ved å håpe.

**Ytelse og drift**

5. **Samtidighet.** Alt over er én klient. `batch=8` og 4 dekoder-lanes er ikke testet med parallelle forespørsler; p95 under last er ukjent.
6. **Nettverks-TTFA.** TTFA på 36–46 ms er målt på localhost. Over SSH/HTTP-tunnel kommer TCP og eventuell proxy i tillegg.
7. **Oppstartstid ~9 s** (hvorav 7,2 s warmup). Trenger tjenestewrapper, health-gate og 「modell lastet»-signal før trafikk.
8. **Robusthet over tid.** Ingen test av minnelekkasje over timer; VRAM 2,2 GB og RAM 257 MB ser bra ut, men er ikke fulgt over tid.
9. **Vulkan er ikke en validert konfigurasjon i repoet.** Vi er på «depend on the installed toolchain and backend operators». Numerisk paritet mot CUDA/CPU er ikke målt (kun tid og ASR). Hvis prosjektet skal følge opp det, bør `tests/readme-commands.sh` og en referansesammenligning kjøres med `--gpu` mot `--cpu`.

**Bygg og pakking**

10. **Byggeavhengigheter på B580:** MSVC + Windows SDK + Rust + Vulkan SDK + CMake/Ninja. Byggmappa er 647 MB, og `cargo build` av tekstnormaliseringen er ~6 min alene. Enten frys binærene eller dokumenter oppsettet som en del av miljøet.
11. **Lisens/NOTICE** for Zyphra-modellen er ikke gjennomgått her.

---

## 11. Filer og reproduserbare kommandoer

### Levert

```
samples/zonos3-ggml/
  01-hilsen.wav … 05-tall.wav        # hovedmålingen (AmericanFemale, seed 1, language no)
  01-hilsen.buffered.wav             # kryssjekk: server-side WAV-koding
  cli-test.wav                       # zonos3-cli --gpu
  de-voice/*.wav                     # samme 5 setninger med tysk referansestemme
  variants/, variants2/*.wav         # temperatur-/stemme-/seed-eksperimenter
  no-clone/                          # kloning med norske referansestemmer (se §12)
    kvinne_varm/*.wav, mann_dyp/*.wav
    results.json, results-no-clone.json, clone-similarity.json, */asr-variants.json
  results.json                       # alle målinger samlet
  results-americanfemale-raw.json    # rå per-forespørsel-data
  asr-no.json, de-voice/asr-variants.json, variants*/asr-variants.json
  capabilities.json, speakers.json, server-startup.log, ctest-full.log, gpu-cpu-usage.csv
research/06-zonos3-ggml-bygg.md      # dette dokumentet
```

### Minimale kommandoer for å gjenta

```powershell
# bygg (forutsetter vcvars64 + cargo + VULKAN_SDK på PATH)
cmake -S F:\nimay\zonos3\servers\ggml -B F:\nimay\zonos3\servers\ggml\build-vulkan `
      -G Ninja -DCMAKE_BUILD_TYPE=Release -DGGML_VULKAN=ON
cmake --build F:\nimay\zonos3\servers\ggml\build-vulkan -j 16

# server
$env:PATH = "F:\nimay\zonos3\servers\ggml\build-vulkan\bin;$env:PATH"
F:\nimay\zonos3\servers\ggml\build-vulkan\zonos3-server.exe `
  F:\nimay\zonos3\servers\ggml\gguf\backbone-ptq.gguf --gpu --port 1919 `
  --tts-default-voices-dir F:\nimay\zonos3\assets\default_voices

# norsk, med tysk referansestemme (anbefalt oppsett per i dag)
curl -s http://127.0.0.1:1919/v2/generate -H 'Content-Type: application/json' `
  -d '{"text":"Hei! Jeg heter Nimay, og jeg snakker norsk.","language":"no","seed":1,"stream":false,"format":"wav","speaker_embedding_id":"default_09d206a5b067ae71","speaker_mode":"embedding"}' `
  --output hei.wav
```

### Hvordan tallene ble målt

- `F:\nimay\tools\measure-zonos3.py` — streaming-TTFA, total, lydlengde, RTF per setning; klokke før forespørsel; skriver `results.json`.
- `F:\nimay\tools\sustained.py` — vedvarende last for GPU/CPU-sampling.
- `F:\nimay\tools\sample-usage2.ps1` — GPU Engine + CPU per prosess hvert 0,5 s.
- `F:\nimay\tools\bench-port.py` + `bench-cpu.ps1` — samme tekst mot `--gpu` (1919) og `--cpu` (1920).
- `C:\Prosjekter\nimay-assistant\.cache\zonos3\asr_check.py` / `asr_variants.py` — WER med nb-whisper-large.

---

## 12. Norsk kloning med norske referansestemmer (tilleggskjøring)

§7.3 viste at aksenten følger referansestemmen: engelsk stemme → engelsk aksent, tysk stemme → nesten feilfritt norsk. Da er spørsmålet om en **ekte norsk referansestemme** gjør ZONOS3 produksjonsdyktig som Nimays stemme. To norske persona-stemmer fra `samples/personas/` (laget med VoxCPM2 voice design, 48 kHz WAV) ble brukt som referanse.

### 12.1 Metode

- Referansefiler lastet opp til `F:\nimay\zonos3\samples\inputs\`:
  `kvinne_varm\samtale.wav` (5,92 s) og `mann_dyp\samtale.wav` (5,12 s).
- Kloning via `POST /v2/generate` med **`speaker_audio_base64`** (rå WAV, base64), `speaker_mode: "embedding"`, `language: "no"`, `seed: 1` — altså ingen forhåndsregistrering, nøyaktig slik oppgaven ba om.
- Samme fem norske setninger, samme målemetode som §6 (klokka starter før forespørselen).
- WER med `nb-whisper-large` som i §7.3; stemmelikhet som cosinus mellom 192-d-embeddingen til referanseklippet og til hver generert setning (begge kodet av serverens egen `spk-encoder`).

### 12.2 Første forsøk feilet: ffmpeg

Første kloneforsøk ga `HTTP 400 {"detail":"could not decode the reference audio (any container ffmpeg reads, at most 60 seconds)"}`.

Årsak: serveren dekoder referanselyd med **ffmpeg**, og `ffmpeg.exe` på PATH er WinGet-shimmen
(`...\Microsoft\WinGet\Links\ffmpeg.exe`), som er et brukket reparse point — Windows-feil **448** (`ERROR_UNTRUSTED_MOUNT_POINT`), samme feil som `ffmpeg -version` ga i PowerShell. Selve binæren under `WinGet\Packages\Gyan.FFmpeg_...\ffmpeg-9.0.2-full_build\bin\ffmpeg.exe` virker.

Løsning: kopierte den ekte binæren til `F:\nimay\tools\ffmpeg.exe` og starter serveren med
`ZONOS3_FFMPEG=F:\nimay\tools\ffmpeg.exe` (ligger innebygd i `tools\zonos3-up.ps1`).

### 12.3 Resultater

**kvinne_varm** (5,92 s referanse, 740 KB base64):

| # | TTFA | Total | Lyd | RTF | ×sanntid | WER | cos mot referanse |
|---|---|---|---|---|---|---|---|
| 01 | 226,8 ms | 650,1 ms | 7,40 s | 0,088 | 11,4× | **6,7 %** | 0,750 |
| 02 | 193,7 ms | 446,6 ms | 3,93 s | 0,114 | 8,8× | **11,1 %** | 0,762 |
| 03 | 199,6 ms | 714,8 ms | 9,07 s | 0,079 | 12,7× | **15,8 %** | 0,771 |
| 04 | 199,7 ms | 529,2 ms | 5,33 s | 0,099 | 10,1× | **0 %** | 0,770 |
| 05 | 191,0 ms | 681,3 ms | 8,60 s | 0,079 | 12,7× | tall som siffer¹ | 0,796 |
| | | | | | | **snitt 01–04: 8,4 %** | **snitt 0,770** |

**mann_dyp** (5,12 s referanse, 640 KB base64):

| # | TTFA | Total | Lyd | RTF | ×sanntid | WER | cos mot referanse |
|---|---|---|---|---|---|---|---|
| 01 | 185,4 ms | 490,8 ms | 4,93 s | 0,099 | 10,0× | **6,7 %** | 0,835 |
| 02 | 185,3 ms | 420,1 ms | 3,47 s | 0,121 | 8,3× | **22,2 %** | 0,786 |
| 03 | 176,4 ms | 594,1 ms | 7,07 s | 0,084 | 11,9× | **15,8 %** | 0,858 |
| 04 | 173,0 ms | 515,3 ms | 5,60 s | 0,092 | 10,9× | **0 %** | 0,827 |
| 05 | 183,6 ms | 601,5 ms | 7,20 s | 0,084 | 11,9× | 69 % rå / **17,6 %** mot verbalisert² | 0,856 |
| | | | | | | **snitt 01–04: 11,2 %** | **snitt 0,832** |

¹ ASR skrev tallene som siffer («fredag 12. desember klokka 14.30 … 1240 kroner»), så WER mot teksten er ikke sammenlignbar; øret/ASR hørte i hvert fall flytende tall.
² Her skrev ASR ord, men hørte «mottatt» for «Motet» og «førtiende» for «førtini».

Typiske feil er nå bare egennavn/tall: «Nimai» for «Nimay», «ark B 580»/«ARK-B 580» for «Arc B580», «Aha» for «Haha». Setning 04 er ordrett riktig i begge stemmer.

### 12.4 Stemmelikhet (er det faktisk samme person?)

Cosinus i modellens eget 192-d-rom:

| Sammenligning | cos |
|---|---|
| kvinne_varm: referanse vs genererte setninger | **0,750–0,796 (snitt 0,770)** |
| mann_dyp: referanse vs genererte setninger | **0,786–0,858 (snitt 0,832)** |
| *kvinne_varm vs mann_dyp (to ulike personer)* | *0,282* |
| *kvinne_varm vs AmericanFemale* | *−0,105* |
| *mann_dyp vs BritishFemale* | *−0,076* |
| *AmericanFemale vs BritishFemale* | *0,138* |

Ulike stemmer ligger på −0,11 … 0,28; klonene ligger på 0,75–0,86. Kloningen treffer altså samme høyttaler med god margin — den er ikke bare «en norsk stemme».

### 12.5 Sammenligning med standardstemmene

| Referansestemme | WER snitt (setning 01–04) | RTF |
|---|---|---|
| AmericanFemale (standard) | **49,5 %** (67 / 11 / 84 / 36) | 0,059–0,075 |
| Tysk standardstemme (Liesel de F 1) | 13,8 % (0 / 44 / 11 / 0) | 0,063–0,074 |
| **kvinne_varm (norsk, klonet)** | **8,4 %** (6,7 / 11,1 / 15,8 / 0) | 0,079–0,114 |
| **mann_dyp (norsk, klonet)** | **11,2 %** (6,7 / 22,2 / 15,8 / 0) | 0,084–0,121 |

Norsk referansestemme er klart best, og heller ikke tregere: RTF 0,08–0,12 = **8–13× sanntid** med kloning på. Til sammenligning ligger VoxCPM2-kjøringene som lagde persona-stemmene på RTF 1,01–1,64 (`samples/personas/results.json`) — altså **omtrent 10× tregere enn sanntid**. ZONOS3 er dermed både raskere og mer norsk-troverdig enn den pipeline som produserte referansen.

### 12.6 Lateness detalj: inline lyd vs forhåndsregistrert stemme

TTFA i tabellene over er 173–227 ms fordi hele WAV-en sendes på nytt i hver forespørsel og dekodes med ffmpeg. Etter at klippet én gang er kodet i prosessen, faller kostnaden til nesten ingenting (målt på samme setning):

| Variant | TTFA | Total |
|---|---|---|
| `speaker_audio_base64` (klippet allerede kodet i denne prosessen) | 40,9 ms | 472,0 ms |
| `speaker_embedding_id` (registrert via `POST /v2/speakers`) | 35,1 ms | 480,5 ms |

Første kall per stemme koster 2,76 s (laster `spk-encoder.gguf` + koder klippet); andre stemme i samme prosess kostet 0,30 s. **Anbefaling for demoen:** registrer klippet én gang (`POST /v2/speakers` med `X-TTS-Session-ID`), og bruk `speaker_embedding_id` videre — da er TTFA ~35 ms, som uten kloning.

### 12.7 Konklusjon for Nimay

- **Ja:** med en norsk referansestemme snakker ZONOS3-Mini forståelig norsk (WER 0–22 % på fire av fem setninger, 0 % på spørsmålssetningen), og stemmen følger referansen (cos 0,77–0,83).
- Kvaliteten er fortsatt ikke perfekt: egennavn («Nimay», «Arc B580») og tall er svakeste punkt, og seed-variansen fra §7.3 er ikke undersøkt på nytt med norsk referanse.
- Hastigheten er overlegen: **8–13× sanntid** med kloning, mot ~1× sanntid for VoxCPM2-pipelinen som lagde persona-stemmene.
- Neste naturlige steg: legg de to norske stemmene inn som faste standardstemmer (lagre `*.embedding.npy` ved siden av WAV-en og pek `--tts-default-voices-dir` dit) slik at demoen slipper opplasting per sesjon, og slå på LACI for å hindre at enkeltord faller ut.

---

## 13. Slik starter du serveren på nytt (én kommando)

Serveren kjører nå på `127.0.0.1:1919`. Den startes på nytt med **én kommando** fra prosjektrota:

```powershell
python tools\rwin.py b580 --script C:\Prosjekter\nimay-assistant\tools\zonos3-up.ps1
```

Skriptet `tools\zonos3-up.ps1` gjør alt:

1. stopper en eventuell kjørende `zonos3-server`,
2. setter `PATH` (backend-DLL-ene i `build-vulkan\bin`) og `ZONOS3_FFMPEG=F:\nimay\tools\ffmpeg.exe`,
3. starter serveren **via WMI** (`Win32_Process.Create`) slik at den er helt løsrevet og overlever at SSH-økta avsluttes (en vanlig `Start-Process` gjør **ikke** det — den dør med SSH-økta, det ble bekreftet),
4. skriver logg til `F:\nimay\zonos3\logs\server-<tidsstempel>.log` og peker `LATEST.txt` dit.

**Serverens parametre:**

| | |
|---|---|
| Arbeidsmappe | `F:\nimay\zonos3\servers\ggml` (ikke strengt nødvendig — alle stier er absolutte) |
| Binær | `F:\nimay\zonos3\servers\ggml\build-vulkan\zonos3-server.exe` |
| Modell | `F:\nimay\zonos3\servers\ggml\gguf\backbone-ptq.gguf` |
| Flagg | `--gpu --port 1919 --tts-default-voices-dir F:\nimay\zonos3\assets\default_voices` |
| Miljø | `PATH` += `...\build-vulkan\bin`; `ZONOS3_FFMPEG=F:\nimay\tools\ffmpeg.exe` |
| Logg | `F:\nimay\zonos3\logs\LATEST.txt` → nyeste `server-*.log` |
| Helse | `GET http://127.0.0.1:1919/v2/health` → `{"status":"ok"}` |

**Vent på at den er klar** (≈10 s kaldt, ≈3 s varmt) og sjekk at GPU-linja er der:

```powershell
python tools\rwin.py b580 "Get-Content (Get-Content F:\nimay\zonos3\logs\LATEST.txt) -Tail 3"
# forventer: zonos3: backend = Vulkan0 | Intel(R) Arc(TM) B580 Graphics; ...
#            zonos3-server: listening on http://127.0.0.1:1919
```

**TTS-kall for demoen** (serveren lytter på `127.0.0.1` på B580 — kjør kallet der, eller tunneler porten):

```powershell
# med norsk referansestemme (raskest: registrer klippet først, se §12.6)
$b64 = [Convert]::ToBase64String([IO.File]::ReadAllBytes('F:\nimay\zonos3\samples\inputs\kvinne_varm.wav'))
$body = @{ text = 'Hei! Jeg heter Nimay.'; language = 'no'; seed = 1; stream = $false; format = 'wav';
           speaker_audio_base64 = $b64; speaker_mode = 'embedding' } | ConvertTo-Json -Compress
Invoke-WebRequest 'http://127.0.0.1:1919/v2/generate' -Method Post -Body $body `
  -ContentType 'application/json' -UseBasicParsing -OutFile hei.wav

# eller med en av standardstemmene (raskest, ingen opplasting)
#   speaker_embedding_id = 'default_09d206a5b067ae71'   (tysk stemme, best av standardstemmene på norsk)
#   speaker_embedding_id = 'default_853b30a7338f306e'   (AmericanFemale, standardvalget)
```

Merknader for integrasjonen:
- `stream: true` (standard) gir float32 PCM 44,1 kHz mono; `format: "wav"` krever `stream: false`.
- Streaming gir første lyd etter ~40 ms, så demoen kan spille mens resten genereres.
- Serveren har ingen autentisering; den lytter bare på `127.0.0.1`. Skal demoen på en annen maskin, bruk SSH-tunnel heller enn å binde til `0.0.0.0`.
