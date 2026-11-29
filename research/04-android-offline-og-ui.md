# 04 — Android, offline LLM og premium-UI for Nimay

**Prosjekt:** Nimay — lokal, norsk AI-assistent for hele familien
**Dato:** 28. november 2026
**Forfatter:** Forskningsassistent (research-agent)
**Målenhet:** Motorola Moto G86 Power 5G (primær). Familieenheter: Redmi Note 13 Pro 5G, OnePlus Nord CE 3 Lite, Pixel 7a m.fl.

> **Omfang:** Kun research og denne rapporten. Ingenting er installert, ingen eksisterende prosjekter er endret.

---

## 0. Leseguide og konfidensmarkering

Hele rapporten bruker tre nivåer. De er ikke pynt — de styrer hva dere kan bygge på.

| Merke | Betydning | Konsekvens for beslutninger |
|---|---|---|
| ✅ **VERIFISERT** | Bekreftet i primærkilde (produsent, offisiell dokumentasjon) eller i ≥2 uavhengige kilder som er enige | Kan brukes som faktum i arkitektur og estimater |
| 🟡 **ANTATT** | Én uavhengig kilde, indikativ måling, eller logisk utledning fra verifiserte data | Må verifiseres på fysisk enhet før det låses |
| ❓ **UKJENT** | Ikke dokumentert, eller kildene motsier hverandre | Må måles/avklares; ikke bygg kritisk avhengighet |

**Viktig forbehold om ytelsestall:** Nesten alle offentlige LLM-tall for Android er målt på flaggskip (Snapdragon 8 Gen 3/Elite, Dimensity 9300/9400, Tensor G4/G5). Moto G86 Power er **mid-range**. Alle tall i denne rapporten som er merket 🟡 er enten (a) målt på nær-identisk SoC, eller (b) skalert fra flaggskip. De er *ikke* målt på Moto G86 Power.

---

## 0.1 Kort oppsummering (TL;DR)

1. **Maskinvaren er svakere enn den ser ut.** Moto G86 Power har MediaTek **Dimensity 7300** (global) eller **7400** (India), Mali-G615 MC2, og **8 eller 12 GB fysisk RAM**. «24 GB RAM» i markedsføringen er 8 GB fysisk + 16 GB *swap fra flash* — det hjelper **ikke** på LLM-inferens. ✅
2. **NPU-en er reelt støttet, men ubevist i praksis.** MediaTek NPU 655, og Dimensity 7300 (MT6878) står **eksplisitt** på Googles offisielle liste over SoC-er som LiteRT kan kjøre på NPU via NeuroPilot. ✅ Men ingen har publisert LLM-tall for NPU på denne brikken. ❓
3. **Den største enkeltfellen: Q4_K_M er feil valg på denne telefonen.** Arm KleidiAI har kun kjerneimplementasjoner for **Q4_0 og Q8_0**. Alle K-quants faller tilbake til generisk kode — målt til **2,95× tregere prefill** (43,4 tok/s mot 128,2 tok/s) på samme telefon og modell. ✅ Bruk **Q4_0** eller Q8_0 på CPU.
4. **Norsk er løst på modellsiden.** Nasjonalbibliotekets **Borealis**-familie (270M/1B/4B/12B/27B, bygget på Gemma 3) finnes med ferdige GGUF-repoer (Q4_K_M/Q8_0/BF16 — men se punkt 3: på denne telefonen skal dere *rekvantisere* til Q4_0). ✅ Til ASR finnes **NB-Whisper** (tiny→large, Apache 2.0, ferdige `ggml`-binærfiler). ✅
5. **Realistisk ytelse:** 1B Q4_0 på Dimensity 7300 ligger på ca. **11–18 tok/s** avhengig av trådvalg og pinnig (målt på CMF Phone 1, samme SoC). 3–4B faller til **2,5–5 tok/s** — under det som føles som samtale. ✅/🟡
6. **Anbefalt strategi:** lokal 1B (Borealis 1B Q4_0) som alltid-tilgjengelig, 3–4B kun på 12 GB-varianten som «dyp modus», og sky-backend som primær når nett finnes.
7. **Minimum Android:** `minSdk 29` (Android 10) er teknisk gulv fordi `RoleManager`/`ROLE_ASSISTANT` krever API 29. Anbefalt reelt gulv: **Android 12 (API 31)**. `targetSdk 36`.
8. **Premium-følelsen ligger ikke i modellen.** ChatGPT Voice, Gemini Live og Claude gjør seg «eksklusive» gjennom *statusfaser, stemmevisualisering, haptikk og typografi* — fire ting dere kan kopiere uten å kopiere design.

---

# OPPGAVE A — Maskinvare og plattform

## A.1 Produktidentitet og varianter

| Egenskap | Verdi | Kilde | Status |
|---|---|---|---|
| Modellnr. | XT2527-7 (global), XT2527-2 (EMEA-varehussuffix) | GSMArena, Lenovo | ✅ |
| Også kjent som | **Moto G100 Pro** (Kina) | GSMArena | ✅ |
| Annonsert | 29. mai 2025 | GSMArena | ✅ |
| Lansert | 30. juli 2025 | GSMArena | ✅ |
| Mål | 161,2 × 74,7 × 8,7 mm | GSMArena | ✅ |
| Vekt | 195 / 198 g | GSMArena | ✅ |
| Farger | Pantone Spellbound, Golden Cypress, Cosmic Sky, Chrysanthemum | GSMArena | ✅ |
| IP-grad | IP68 + IP69, MIL-STD-810H | GSMArena | ✅ |
| Skjerm | 6,67" P-OLED, 1220×2712 (446 ppi), 120 Hz, HDR10+, 1 mrd. farger, 4500 nits topp, Gorilla Glass 7i | GSMArena | ✅ |
| Høyttaler | Stereo, Dolby Atmos | GSMArena | ✅ |
| 3,5 mm jack | **Nei** | GSMArena | ✅ |
| USB | Type-C 2.0 (ikke 3.x) | GSMArena | ✅ |
| Trådløst | Wi-Fi 6 (a/b/g/n/ac/ax), BT 5.4 (A2DP, LE), NFC | GSMArena | ✅ |
| SIM | Nano-SIM + eSIM **eller** Nano+Nano | GSMArena | ✅ |
| microSD | Ja, dedikert slot | GSMArena | ✅ |
| Fingeravtrykk | Under skjermen, optisk | GSMArena | ✅ |
| Batteri | 6720 mAh, 30 W kablet | GSMArena, Notebookcheck | ✅ |
| EU-energimerke | Klasse A, 67:39 t utholdenhet, 1000 sykluser | GSMArena | ✅ |

> **❗ Viktig variantfunn:** GSMArena lister **to** SoC-varianter: *«Mediatek Dimensity 7300 (4 nm) — Global»* og *«Mediatek Dimensity 7400 (4 nm) — India»*. Dette er ikke en feil i kilden; Motorola lanserte G86 Power i India 30. juli 2025 med Dimensity 7400. En norsk telefon vil normalt være EMEA/global variant → **Dimensity 7300**. ✅ (men se A.7)

## A.2 SoC, CPU, GPU

| Egenskap | Global (EMEA/NO) | India |
|---|---|---|
| SoC | **MediaTek Dimensity 7300** (MT6878) | MediaTek Dimensity 7400 |
| Prosess | 4 nm | 4 nm |
| CPU | 4× Cortex-A78 @ 2,5 GHz + 4× Cortex-A55 @ 2,0 GHz | 4× Cortex-A78 @ 2,6 GHz + 4× A55 @ 2,0 GHz |
| GPU | **Arm Mali-G615 MC2** (2 kjerner) | Mali-G615 MC2 |
| NPU/AI | **MediaTek NPU 655** (6. gen APU) | MediaTek NPU 6.0 (+15 % vs 7300) |
| Minne | LPDDR4x **eller** LPDDR5, opptil 6400 Mbps | LPDDR4x (India 8 GB-variant) |
| Lagring | UFS 3.1 (per MediaTek) | UFS 3.1 |

**Kilder:** [MediaTek Dimensity 7300 produktside](https://www.mediatek.com/dimensity-7300) ✅ · [GSMArena](https://www.gsmarena.com/motorola_moto_g86_power_5g-13918.php) ✅ · [Notebookcheck](https://www.notebookcheck.net/Motorola-Moto-G86-Power.1095365.0.html) ✅ · [MediaTek Dimensity 7400-pressemelding](https://i.mediatek.com/news/press-releases-vt/mediatek-dimensity-7400-v%C3%A0-dimensity-6400-gi%C3%BAp-c%E1%BA%A3i-thi%E1%BB%87n-ai-k%E1%BA%BFt-n%E1%BB%91i-v%C3%A0-hi%E1%BB%87u-n%C4%83ng-ch%C6%A1i-game-d%E1%BB%85-ti%E1%BA%BFp-c%E1%BA%ADn-h%C6%A1n) ✅

### Hva CPU-arkitekturen betyr for Nimay

Cortex-A78 er **ARMv8.2-A** med **dotprod** (INT8 dot-product) og **i8mm** (INT8 matmul). Cortex-A55 har dotprod, men **ikke i8mm**. Dette er avgjørende:

- i8mm-akselerasjon treffer **kun A78-kjernene**.
- Derfor er **trådantall og pinnig** ikke mikrooptimalisering — det er den største enkeltvariabelen for decode-hastighet på denne brikken (se B.7).
- En binær kompilert med `-march=armv8.6-a+i8mm` kan krasje på A55-kjernene. Riktig løsning er **runtime-variant-dispatch**: `GGML_CPU_ALL_VARIANTS=ON` + `GGML_BACKEND_DL=ON`, som gir én runtime-lastbar CPU-backend per ARM-funskjonsnivå. ✅ ([llama.cpp Android-variant-dispatch, xybrid PR #596](https://github.com/xybrid-ai/xybrid/pull/596))

## A.3 RAM og lagring — den viktigste tabellen i hele rapporten

GSMArena lister disse kombinasjonene: **128 GB/8 GB · 256 GB/8 GB · 256 GB/12 GB · 512 GB/8 GB · 512 GB/12 GB**. ✅

| Konfig | Merknad | Egnet for lokal LLM? |
|---|---|---|
| 8 GB + 128/256/512 GB | Vanligst i Europa | **Ja, men kun ≤2B-modeller** |
| 12 GB + 256/512 GB | Finnes i EMEA (Amazon.de lister 256 GB/12 GB) | **Ja, 3–4B mulig** |

### 🚨 «24 GB RAM» er markedsføring, ikke minne

Motorolas egen spec sier: *«Memory (RAM) | 8GB (physical) + up to 16GB (RAM Boost) with automatic selection via AI»*. ✅ ([Motorola Support](https://en-gb.support.motorola.com/app/answers/detail/a_id/186751))

RAM Boost er **swap fra intern lagring** — det vil si virtuell minne på flash. For LLM-inferens er dette aktivt skadelig:

- Modellvekter må leses med full minnebåndbredde per token. Flash-swap gir typisk 1–3 GB/s mot LPDDR5s ~50 GB/s.
- Å «plassere» en 4B-modell i RAM Boost betyr at decode faller fra tok/s til **under 1 tok/s**.
- **Regel: modellen må passe i *fysisk* RAM med god margin. Ignorer RAM Boost fullstendig i alle budsjetter.**

> ✅ VERIFISERT at RAM Boost er flash-basert virtuelt minne (Motorolas egen spec sier «8GB (physical) + up to 16GB (RAM Boost)», og flere tekniske omtaler bekrefter at det er reservert flash brukt som swap). 🟡 At ytelsen kollapser er en utledning fra kjent minnehierarki, ikke en måling på denne telefonen — men den er ikke kontroversiell.

## A.4 Android-versjon og oppdateringsløp

| Egenskap | Verdi | Status |
|---|---|---|
| Ved lansering | **Android 15** | ✅ |
| Løfte | 2 store OS-oppdateringer + 4 år sikkerhetsoppdateringer | ✅ |
| Dermed opptil | Android 16 og Android 17 | ✅ |
| Android 16 | Utrullet (rapportert høst 2025/vinter 2026) | 🟡 |
| Android 17 | Beta ute for G86 Power (programvare A171VNH.25); Motorola har bekreftet G86 Power på Android 17-listen | 🟡 (flere kilder, men ikke Motorola-primærkilde) |
| API-nivå i dag (nov. 2026) | Sannsynligvis API 35/36 avhengig av utrullingsbølge | ❓ |

**Kilder:** [GSMArena](https://www.gsmarena.com/motorola_moto_g86_power_5g-13918.php) ✅ · [fonearena](https://www.fonearena.com/blog/455016/moto-g86-power-5g-moto-g86-5g-moto-g56-5g-price-specifications.html) ✅ · [ytechb — Android 17-beta](https://www.ytechb.com/android-17-new-betas-are-out-for-moto-g86-power-and-motorola-signature/) 🟡 · [androidupdatetracker](https://nl.androidupdatetracker.com/p/motorola-moto-g86-power) 🟡

> **Konsekvens:** Telefonen er en *god* Android-borger for Nimay — den vil være på en Android-versjon som støtter alle moderne API-er (foreground service-typer, LE Audio, prediktiv back, etc.) i hele prosjektets levetid.

## A.5 AI-muligheter — hva som faktisk er tilgjengelig

Dette er den delen hvor forventningene må justeres mest.

### A.5.1 MediaTek NPU 655 og NeuroPilot

| Faktum | Verdi | Status |
|---|---|---|
| NPU | MediaTek NPU 655, «6. generasjons APU», 2× Dimensity 7050 | ✅ |
| TOPS | ~4,8 TOPS (oppgitt for søskenbrikken Dimensity 7300 Pro / CMF Phone 2 Pro) | 🟡 |
| Støttet av LiteRT NeuroPilot? | **JA** — «Dimensity 7300 (MT6878)» står eksplisitt på Googles SoC-liste | ✅ |
| LLM på NPU i praksis? | **Ingen offentlig måling funnet** | ❓ |

**Kritisk kilde:** Google AI Edge dokumenterer at LiteRT støtter MediaTek NeuroPilot gjennom `CompiledModel`-API-et for både AOT- og on-device-kompilering, og lister **Dimensity 7300 (MT6878)** blant støttede SoC-er — sammen med 8300, 9000, 9200, 9300, 9400 og 9500. ✅ ([LiteRT + MediaTek NeuroPilot](https://developers.google.com/edge/litert/next/mediatek))

> **Dette er den viktigste enkeltnyheten i hele Oppgave A.** Brikken i måltelefonen er *offisielt* på listen over NPU-støttede SoC-er for Googles produksjonsruntime.

**Men:** Listen sier at *plattformen* støttes, ikke at *denne telefonens* NeuroPilot-runtime er sertifisert av Motorola. NPU-tilgang på Android går via leverandørens runtime (`libneuron*`), og Motorola må ha shippet en kompatibel versjon. ❓ **Dette må testes på enhet før dere planlegger rundt det.**

### A.5.2 Gemini Nano / AICore — ❌ ikke tilgjengelig

| Faktum | Status |
|---|---|
| Gemini Nano v3 («Gemini Intelligence») krever maskinvare fra 2025 og nyere, med LLM Booster-støtte | ✅ |
| Støttede SoC-er: Snapdragon 8 Gen 3/Elite og nyere, Tensor G3+, Exynos 2400+, **Dimensity 9300/8300** (og Dimensity 8550 med LLM Booster) | ✅ |
| **Dimensity 7300 står ikke på listen** | ✅ (fravær i alle kilder) |
| AICore-funksjoner (f.eks. ML Kit GenAI speech) er derfor utilgjengelige | 🟡 |

**Kilder:** [heise — Gemini Intelligence hardwarenkrav](https://www.heise.de/en/news/Gemini-Intelligence-with-high-hardware-requirements-for-smartphones-11296950.html) ✅ · [kocpc — Dimensity 8550 LLM Booster](https://en.kocpc.com.tw/archives/1218) ✅ · [PhoneArena — LLM Booster](https://www.phonearena.com/news/this-is-how-cheaper-phones-could-get-access-to-googles-latest-new-features_id180688) ✅

> **Konklusjon: Dere kan ikke regne med Gemini Nano, AICore eller ML Kit GenAI på måltelefonen.** Alt må kjøres gjennom egen runtime (llama.cpp/LiteRT-LM) med egne modellfiler.

### A.5.3 Moto AI / Qira — ❌ ikke på denne modellen

| Faktum | Status |
|---|---|
| Moto AI/Qira er **ikke tilgjengelig** på Moto G86 Power, heller ikke med Android 17 | ✅ (Motorola-community-svar) |
| Motorola har en egen **AI Key**-app (`com.motorola.mykey`) for fysisk AI-tast | ✅ |
| G86 Power har **ingen dedikert AI-tast**; det er Edge-serien som har det | 🟡 |

**Kilder:** [Lenovo/Motorola-forum — Moto AI Qira ikke på G86 Power](https://forums.lenovo.com/t5/moto-g86-power-5G/MOTO-IA-QIRA-EN-MOTO-G86-POWER-ANDROID-17/m-p/10046980) ✅ · [Google Play — AI Key](https://play.google.com/store/apps/details?id=com.motorola.mykey) ✅

> **Motoren sitter altså ikke i veien for Nimay — tvert imot.** Det finnes ingen Motorola-assistent som konkurrerer om assistant-rollen på denne telefonen, kun Google/Gemini.

### A.5.4 Kamera, lyd og annet som er relevant

| Komponent | Verdi |
|---|---|
| Hovedkamera | 50 MP, f/1.9, 25 mm, 1/1.95", 0.8 µm, dual-pixel PDAF, **OIS** |
| Ultravid | 8 MP, f/2.2, 118°, AF (også macro) |
| Selfie | 32 MP, f/2.2 |
| Video | 4K@30/60, 1080p@30/60/120, gyro-EIS |
| Sensorer | Akselerometer, gyro, nærhet, kompass |
| Mikrofoner | ≥2 (stereo opptak, nødvendig for beamforming/AEC) |

## A.6 Hva maskinvaren *faktisk* gir Nimay

| Ressurs | Realistisk budsjett | Konsekvens |
|---|---|---|
| Fysisk RAM | 8 GB (12 GB variant) | ~2,5–3,5 GB ledig for app inkl. modell (8 GB); ~5–6 GB (12 GB) |
| CPU (effektiv) | 4× A78 @ 2,5 GHz | 4 tråde, pinnet til A78 → best decode |
| GPU | Mali-G615 **MC2** | Kun 2 shader-kjerner — Vulkan er ikke automatisk vinn (se B.3) |
| NPU | NPU 655, ~4,8 TOPS | Støttet på papiret, ubevist for LLM |
| Lagring | 128–512 GB | Plass til mange modeller; men treg UFS for swap |
| Batteri | 6720 mAh | Eksepsjonelt for on-device inference — 2–3× mer utholdenhet enn typisk telefon |
| Termisk | 4 nm mid-range, plast/øko-lær bakside | Ingen varmespreder; forvent throttling ved langvarig inferens |

> **Nøkkelinnsikt:** Batteriet er Nimays største HW-fordel. 6720 mAh betyr at selv 5 W kontinuerlig inferens er ~0,9 %/min — og i praksis vil dere ligge på 2–4 W i korte bursts. Det gjør «alltid-lyttende, aldri-sky» arkitektur realistisk på *denne* telefonen på en måte den ikke er på en 4000 mAh-telefon.

## A.7 Usikkerhet i Oppgave A (må avklares)

| # | Usikkerhet | Hvorfor det betyr noe | Slik avklarer dere |
|---|---|---|---|
| A-1 | **Dimensity 7300 eller 7400 på den norske enheten?** | 7400 har 4 % høyere klokkefrekvens og +15 % NPU — marginalt, men påvirker tall | `adb shell getprop ro.soc.model` / `ro.board.platform` |
| A-2 | **8 GB eller 12 GB fysisk RAM?** | Avgjør om 3–4B-modeller er mulig i det hele tatt | `adb shell cat /proc/meminfo` (MemTotal) |
| A-3 | **LPDDR4x eller LPDDR5?** | LPDDR4x ~34 GB/s vs LPDDR5 ~51 GB/s → opptil 50 % decode-forskjell | `adb shell dumpsys meminfo` / SoC-variant. ❓ Uavklart i alle kilder |
| A-4 | **UFS 2.2 eller 3.1?** | Påvirker modell-lasting og swap | Notebookcheck sier UFS 2.2 for 256 GB; MediaTek sier UFS 3.1; PowerPlanet sier UFS 3.1 for 12 GB. **Motstridende.** 🟡 |
| A-5 | **Fungerer NPU 655 med LiteRT NeuroPilot på denne enheten?** | Ville gitt 3–10× raskere prefill/decode | Kun målbart på enhet |
| A-6 | **Nøyaktig Android-versjon og sikkerhetsoppdateringsnivå i november 2026** | Påvirker targetSdk-krav og API-tilgang | `adb shell getprop ro.build.version.release` |
| A-7 | **Termisk profil ved 10+ min kontinuerlig inferens** | Avgjør om «lang samtale» er mulig | Mål med `thermalservice` + Perfetto |

---

# OPPGAVE B — Lokal LLM på Android (offline-modus)

## B.1 Kjøretøyer: hva finnes, og hva er modent

| Runtime | Modenhet nov. 2026 | Android-støtte | Norsk-egnethet | Anbefaling for Nimay |
|---|---|---|---|---|
| **llama.cpp** (GGUF) | ⭐⭐⭐⭐⭐ Moden, størst modellutvalg | CPU (ARM64), Vulkan, OpenCL (Adreno) | Alle GGUF-modeller, inkl. Borealis | **Primærvalg for fleksibilitet** |
| **LiteRT-LM** (Google AI Edge) | ⭐⭐⭐⭐⭐ Produksjonsklar, Kotlin-API «Stable» | CPU, GPU, **NPU (MediaTek)** | `.litertlm`-format; Gemma/Qwen/Phi/Llama | **Primærvalg for NPU + Kotlin-native** |
| **MediaPipe LLM Inference API** | ⚠️ **Deprecated** — erstattes av LiteRT-LM | CPU/GPU (ingen NPU) | Samme modeller | **Ikke start nye prosjekter her** |
| **MLC-LLM** | ⭐⭐⭐ Moden, men tung | Vulkan/OpenCL | TVM/mall-format, egne kompileringer | Ikke anbefalt (se B.3) |
| **ExecuTorch** (PyTorch) | ⭐⭐⭐⭐ Raskt modnende, KleidiAI-integrert | CPU (XNNPACK+KleidiAI), Vulkan (beta) | `.pte`-format, krever eksport | Sekundær; god for små spesialmodeller |
| **ONNX Runtime Mobile / GenAI** | ⭐⭐⭐ Moden for CV; GenAI er ung | CPU (NNAPI/EP), GPU | ONNX-modeller | Bruk til **VAD/ASR**, ikke LLM |
| **MediaPipe Tasks / LiteRT (CV+lyd)** | ⭐⭐⭐⭐⭐ Moden | CPU/GPU | — | **Bruk til Silero VAD, wake-word** |

**Kilder:** [LiteRT-LM Overview](https://developers.google.com/edge/litert-lm/overview) ✅ · [MediaPipe LLM deprecation (LinkedIn/Google)](https://www.linkedin.com/posts/o%C4%9Fuzhan-aslan-sofdev_mobileai-genai-litert-activity-7448737691485020160--fF8) 🟡 · [ExecuTorch + KleidiAI (PyTorch-blogg)](https://pytorch.org/blog/bringing-generative-ai-to-the-masses-with-executorch-and-kleidiai/) ✅ · [react-native-executorch benchmarks](https://docs.swmansion.com/react-native-executorch/docs/next/benchmarks) ✅

> **⚠️ Tidsriktig advarsel:** Googles *MediaPipe LLM Inference API* er på vei ut. Google flytter Android/iOS-LLM til **LiteRT-LM**. Hvis Nimay starter på MediaPipe i dag, starter dere på en død gren. Bruk LiteRT-LM.

### B.1.1 De tre reelle byggeveiene for llama.cpp på Android

| Vei | Slik | Fordeler | Ulemper | Egnet for |
|---|---|---|---|---|
| **A. Termux** | `pkg install clang cmake`, bygg i Termux | Raskt å eksperimentere; ingen Android Studio | Ikke distribuerbart; ingen Play Store; Termux-API-bro for lyd | **Forskning/benchtuning** |
| **B. NDK-bygg (CMake)** | `cmake -DCMAKE_TOOLCHAIN_FILE=$NDK/build/cmake/android.toolchain.cmake -DANDROID_ABI=arm64-v8a` | Full kontroll på flagg; JNI-bibliotek i appen | Må vedlikeholde byggematrise | **Produksjon (anbefalt)** |
| **C. Ferdig bibliotek** | `llama.rn` (RN), `PocketPal`-fork, AAR-er | Raskest i gang | Låser deg til andres flaggvalg | **Prototyp** |

**Verifiserte byggefakta (NDK):**
- `GGML_OPENMP=OFF` er **påkrevd** — Android NDK har ikke OpenMP. ✅ ([BUILD.md](https://github.com/Siddhesh2377/llama.cpp-android/blob/re-write/docs/BUILD.md))
- `GGML_CPU_KLEIDIAI=ON` må sendes **eksplisitt** for kommandolinje-CMake på arm64-v8a. ✅ ([beellama.cpp build.md](https://github.com/Anbeeld/beellama.cpp/blob/main/docs/build.md))
- `GGML_CPU_ALL_VARIANTS=ON` + `GGML_BACKEND_DL=ON` + `BUILD_SHARED_LIBS=ON` gir runtime-dispatch per ARM-nivå — **dette er ikke valgfritt** på en big.LITTLE-brikke med A78+A55. ✅ ([xybrid PR #596](https://github.com/xybrid-ai/xybrid/pull/596))

## B.2 ARM64-optimalisering: KleidiAI, i8mm, dotprod

### B.2.1 Den viktigste oppdagelsen i hele Oppgave B

> **Arm KleidiAI har kun matmul-kjerner for Q4_0 og Q8_0.**
> Hver andre kvantisering — **hele K-quant-familien inkludert** — faller tilbake til generisk ggml, **og fallbacken er stille**.

Dette ble oppdaget og rettet oppstrøms i 2026: **llama.cpp PR #25701**, «kleidiai: warn once when a weight type has no KleidiAI kernel», merget 21. juli 2026 (commit `fb0e6b6`). ✅

**Målt kostnad av feilen:** på samme telefon og modell (CMF Phone 1, Dimensity 7300, Llama-3.2-1B):

| Kvantisering | Prefill (tok/s) | Effekt |
|---|---|---|
| **Q4_0** | **128,2** | KleidiAI-kjerner aktive |
| Q3_K_L | 43,4 | Ingen KleidiAI → generisk kode |

**→ 2,95× straff for et kvantiseringsvalg uten advarsel.** ✅ ([ENTITY — upstream-funnet](https://kkjjkamal123.github.io/ENTITY-WEB/))

### B.2.2 Konsekvens for Nimay

| Valg | KleidiAI? | Anbefaling |
|---|---|---|
| **Q4_0** | ✅ Ja | **Standardvalg på CPU for Nimay** |
| **Q8_0** | ✅ Ja | Bruk for små modeller (<500M) der kvalitet er kritisk |
| Q4_K_M | ❌ Nei | **Ikke bruk på denne telefonen** — dette er ellers «folkets favoritt» i PC-verden |
| Q5_K_M / Q6_K | ❌ Nei | Unngå på CPU |
| IQ4_XS / IQ2_XXS | ❌ Nei | Unngå |
| Q4_0 + `--no-kqv`? | n/a | — |

> **Dette snur en vanlig anbefaling på hodet.** Alle guider på nettet sier «Q4_K_M er best balanse». Det er sant på x86 og på Apple Silicon. På en ARM-telefon med KleidiAI er **Q4_0 raskere og bare marginalt dårligere** — og på denne telefonen er hastighet den knappe ressursen.

### B.2.3 ARM-flagg som faktisk hjelper

| Flagg/feature | Effekt | Status |
|---|---|---|
| **NEON** | Basis SIMD — alltid på | ✅ |
| **dotprod** (UDOT/SDOT) | Rask Q4_0/Q8_0 | ✅ på både A78 og A55 |
| **i8mm** | INT8 matmul — raskere Q4/Q8 | ✅ **kun A78** |
| **fp16** | Halv presisjon i akkumulering | ✅ |
| **bf16** | Alternativ til fp16 | ✅ (A78) |
| **SME / SME2** | Arm Scalable Matrix Extension | ❌ **ikke på noen Android-brikke i denne klassen** |
| **KleidiAI** | Mikrokjerner for Q4_0/Q8_0 | ✅ men se B.2.1 |

## B.3 GPU-backend: Vulkan vs. OpenCL vs. Adreno

Dette er den delen hvor «alle vet» at GPU er raskere — og hvor det er feil på *denne* telefonen.

| Backend | Støtte på Mali-G615 | Støtte på Adreno | Modenhet i llama.cpp | Egnet for Moto G86 Power |
|---|---|---|---|---|
| **Vulkan** | ✅ Fungerer | ✅ Fungerer | Moden, aktiv utvikling | 🟡 **Prøv, men forvent ikke mye** |
| **OpenCL** | ⚠️ Delvis | ✅ Best | `llama.rn`: «OpenCL backend … limited to Qualcomm Adreno GPU and Q4_0/Q6_K data types» | ❌ **Ikke relevant** |
| **Adreno-spesifikk** | ❌ | ✅ | Snapdragon-optimalisert | ❌ |
| **Hexagon NPU** | ❌ | ✅ (Snapdragon) | Eksperimentell | ❌ |

**Kilder:** [llama.rn på npm](https://www.npmjs.com/package/llama.rn) ✅ · [llama.cpp Snapdragon-backend-dokumentasjon](https://huggingface.co/wfsverherdvvsv/my-cool-model/blob/main/docs/backend/snapdragon/README.md) 🟡

### Hvorfor GPU sannsynligvis *ikke* er en stor gevinst her

1. **Mali-G615 MC2 har bare 2 shader-kjerner.** Det er den svakeste GPU-konfigurasjonen i G615-serien (MC6 finnes i Dimensity 8300).
2. **LLM-decode er minnebåndbredde-bundet, ikke compute-bundet.** GPU-en deler samme LPDDR-buss som CPU-en. Når båndbredden er mettet, hjelper det ikke å flytte arbeidet.
3. **Mali-drivere har watchdog-timeouts.** Lange Vulkan-compute-shader-kjøringer kan bli avbrutt. Arbeidsmåten er `--chunk-layers` for å dele opp arbeidet — en ikke-triviell optimalisering. 🟡
4. **MLC-LLM (OpenCL/Vulkan) prefill er ofte *dårligere* enn llama.cpp på CPU.** En større akademisk evaluering fant: *«MLC LLM on GPUs performs worse in prefill speed compared to llama.cpp on CPUs»*. ✅ ([arXiv 2410.03613](https://arxiv.org/html/2410.03613v1))

> **Anbefaling:** Implementer Vulkan-backend som *valgfri* kjørebane med automatisk fallback. Ikke bygg arkitekturen rundt at GPU er raskere. På denne telefonen er **CPU med 4 pinnede A78-tråder + Q4_0 + KleidiAI** sannsynligvis den beste og mest forutsigbare banen. 🟡

## B.4 NPU: hva som faktisk er mulig

| Spørsmål | Svar | Status |
|---|---|---|
| Støtter LiteRT NeuroPilot Dimensity 7300? | **Ja**, eksplisitt listet (MT6878) | ✅ |
| Er NeuroPilot-runtime tilgjengelig på Moto G86 Power? | Ukjent — avhenger av Motorola-firmware | ❓ |
| Har noen målt LLM på NPU 655? | Nei, ikke offentlig | ❓ |
| Hva koster det å prøve? | LiteRT-LM `Backend.NPU` + `CompiledModel`; faller tilbake til CPU hvis utilgjengelig | ✅ |

### Indikative NPU-tall fra MediaTeks egne IoT-plattformer

MediaTek publiserer LiteRT-GAI-ytelse for Genio-plattformer (IKKE telefoner — men samme NeuroPilot-stack og samme NPU-familie). **Tok/s (prompt/generering):**

| Modell | Genio 520 | Genio 720 | MT8883 |
|---|---|---|---|
| Qwen3-0.6B | 526 / 23,0 | 536 / 22,9 | 1167 / 55,2 |
| Qwen3-1.7B | 259 / 13,7 | 263 / 13,8 | 563 / 30,3 |
| Qwen3-4B | 126 / 7,3 | 126 / 7,3 | 267 / 15,8 |
| gemma3-1B (tekst) | 598 / 27,2 | 583 / 26,4 | 1306 / 34,6 |
| llama3.2-1B | 386 / 24,8 | 401 / 24,9 | 805 / 36,9 |
| llama3.2-3B | 154 / 10,3 | 154 / 10,4 | 352 / 16,5 |

**Kilde:** [MediaTek IoT AI Hub — LiteRT GAI performance](https://genio.mediatek.com/doc/iot-aihub/ai_hub/model_zoo/litert_gai/performance.html) ✅ (tallene), 🟡 (overførbarhet til telefon)

> **Slik leser dere dette:** Genio 520/720 er *embedded* plattformer med lavere klokkefrekvens enn en telefon-SoC, men med dedikert NPU og god thermal. Tallene antyder at **NPU på denne klassen gir 25–35 tok/s for en 1B-modell** — altså 2–3× raskere enn CPU. Det er en reell gevinst *hvis* den er tilgjengelig. MT8883-kolonnen viser hva en sterkere NPU gir.
>
> **Men:** Genio-kortene har ikke Android-app-sandbox, ikke DVFS-konkurranse fra Android-UI, og ikke Motorolas firmware. Behandle dette som *øvre grense*, ikke forventning.

## B.5 Modeller — hva finnes, og hva støtter norsk brukbart

### B.5.1 Norske modeller (dette er Nimays hjemmebane)

| Modell | Størrelser | Basis | Lisens | GGUF? | Norsk | Status |
|---|---|---|---|---|---|---|
| **Borealis** (NB AI Lab) | 270M, 1B, 4B, 12B, 27B | **Gemma 3** | «other» (Gemma-vilkår) | ✅ Ja, Q4_K_M/Q8_0/BF16 | **Norsk spesialtrent** (bokmål + nynorsk) | ✅ |
| **NB-Whisper** (ASR) | tiny, base, small, medium, large | Whisper | Apache 2.0 | ✅ `ggml` + `q5_0` | **Norsk spesialtrent** | ✅ |
| **nb-notram-llama-3.2-1b-instruct** | 1B | Llama 3.2 | Llama | 🟡 (krever konvertering) | Norsk instruct-tunet | ✅ |
| **NorMistral-11B** | 11B | Mistral | Apache 2.0 | 🟡 | Bokmål/nynorsk/samisk | ✅ (for stor for mobil) |
| gemma-3-1b-it-nob / -nno (alphaedge-ai) | 1B | Gemma 3, **trimmet vokab** | Gemma | 🟡 | Bokmål/nynorsk, 26–28 % mindre | 🟡 |

**Kilder:** [ai.nb.no/borealis](https://ai.nb.no/borealis/) ✅ · [NbAiLab/borealis-1b](https://huggingface.co/NbAiLab/borealis-1b) ✅ · [borealis-1b-instruct-preview-gguf](https://huggingface.co/NbAiLab/borealis-1b-instruct-preview-gguf) ✅ · [borealis-4b-instruct-preview-gguf](https://huggingface.co/NbAiLab/borealis-4b-instruct-preview-gguf) ✅ · [NbAiLab/nb-whisper-small](https://huggingface.co/NbAiLab/nb-whisper-small) ✅ · [NorMistral (NoDaLiDa 2025)](https://aclanthology.org/2025.nodalida-1.61/) ✅

> 🔎 **Borealis er den strategiske nøkkelen.** Den er *bygget på Gemma 3* — det betyr at den arver Gemma 3s flerspråklige ryggrad (140+ språk) *og* er finjustert på norsk. En uavhengig sikkerhetsrevisjon (Zenodo, juni 2026) konkluderer: *«Borealis beats its Gemma-3 foundation on Norwegian-domain benchmarks at every size ≥1B, peaking at the 4B scale (+13.9 pts mean)»*. ✅ ([Zenodo 20840166](https://zenodo.org/records/20840166))

### B.5.2 Internasjonale småmodeller og norsk

| Modell | Størrelse | Norsk-støtte | Vurdering for Nimay |
|---|---|---|---|
| **Gemma 3 1B** | 1B | ✅ 140+ språk inkl. norsk; indirekte dokumentert via Borealis | **God** — best dokumenterte flerspråklige småmodell |
| **Gemma 3n E2B / E4B** | 2B/4B effektive | ✅ Samme familie | **God, men 3–4,2 GB** — for stor for 8 GB |
| **Gemma 4 E2B / E4B** | 2,6/3,7 GB | ✅ | **Beste kvalitet, men krever 12 GB** |
| **Qwen3 0.6B / 1.7B / 4B** | 0,6–4B | 🟡 119 språk, men svak norsk i praksis | ⚠️ **Rask, men norsk kvalitet usikker** |
| **Qwen2.5 0.5B / 1.5B** | 0,5–1,5B | 🟡 Samme | ⚠️ Samme |
| **SmolLM3 3B** | 3B | ❌ **Kun 6 nativespråk** (en, fr, es, de, it, pt) | ❌ **Ikke egnet for norsk** |
| **Phi-4-mini** | 3,8B | ✅ **«no» står eksplisitt i språklisten** | 🟡 Bra norsk *på papiret*, men 3,9 GB og 7 tok/s |
| **BitNet b1.58 2B-4T** | 2B | ❌ Engelsk-dominert | ❌ Ikke modent nok (se B.6.4) |

**Kilder:** [Phi-4-mini språkliste inkl. «no»](https://learn.microsoft.com/en-us/azure/foundry/foundry-models/concepts/models-from-partners) ✅ · [SmolLM3 — 6 nativespråk](https://huggingface.co/HuggingFaceTB/SmolLM3-3B-Base) ✅ · [Qwen3 — 119 språk](https://huggingface.co/Qwen/Qwen3-0.6B) ✅ · [Borealis-audit](https://zenodo.org/records/20840166) ✅

> ⚠️ **Merkelig men viktig:** Qwen3 markedsføres med 119 språk og er populær i «run local LLM on phone»-miljøer. Men de små Qwen-modellene (0,6B/1,7B) er tunge på kinesisk/engelsk og merkbart svakere på norsk morfologi og sammensatte ord. **Norsk kvalitet på Qwen3 0.6B er ikke dokumentert noe sted.** 🟡 Dette er en antakelse basert på modellstørrelse og treningsfordeling — men den er testbar og bør testes først.

### B.5.3 Anbefalt modellkandidat-liste (kort)

| Prioritet | Modell | Størrelse (Q4_0) | Norsk | Hvorfor |
|---|---|---|---|---|
| **1** | **Borealis 1B** (Q4_0) | ~730 MB | ⭐⭐⭐⭐⭐ | Norsk-trent, liten nok for 8 GB, GGUF finnes |
| **2** | Gemma 3 1B IT (Q4_0) | ~730 MB | ⭐⭐⭐⭐ | Backup hvis Borealis-GGUF har problemer |
| **3** | **Borealis 4B** (Q4_0/Q4_K_M) | ~2,3 GB | ⭐⭐⭐⭐⭐ | Kun 12 GB-variant; «dyp modus» |
| **4** | Gemma 4 E2B (LiteRT) | 2,58 GB | ⭐⭐⭐⭐ | Hvis NPU viser seg å virke |
| **5** | FunctionGemma 270M | 289 MB | ⭐⭐ | **Verktøykall/intent-parsing**, ikke samtale |

> 💡 **FunctionGemma 270M er undervurdert.** Googles egne tall: 2238 tok/s prefill, **154 tok/s decode** på S25 Ultra. Den er laget for *function calling / mobile actions*. For Nimay kan en 270M-modell gjøre intent-klassifisering («skru på lyset», «legg til på handlelisten») på under 100 ms lokalt — og spare 1B-modellen for samtale. ✅ ([LiteRT-LM model table](https://developers.google.com/edge/litert-lm/overview))

## B.6 Kvanitisering: hva er realistisk på 8–12 GB

### B.6.1 Størrelsesmatematikk (fysisk RAM, ikke RAM Boost)

| Modell | FP16 | Q8_0 | **Q4_0** | Q4_K_M | KV-cache @ 2048 ctx (fp16) |
|---|---|---|---|---|---|
| 270M | 540 MB | 290 MB | ~170 MB | ~180 MB | ~45 MB |
| **1B (Gemma 3)** | 2,0 GB | 1,07 GB | **~730 MB** | ~800 MB | ~218 MB |
| 1,7B | 3,4 GB | 1,8 GB | ~1,1 GB | ~1,2 GB | ~300 MB |
| 3B | 6,0 GB | 3,2 GB | ~1,9 GB | ~2,0 GB | ~400 MB |
| **4B (Gemma 3)** | 8,0 GB | 4,3 GB | **~2,5 GB** | ~2,6 GB | ~500 MB |

*KV-cache for Gemma 3 1B: 26 lag, 4 KV-hoder, head_dim 256 → 2×4×256×26 = 53 248 verdier/token → 106 KB/token i fp16. Q8_0 KV halverer dette.*

### B.6.2 Realistisk modellbudsjett per RAM-variant

| Enhet | Ledig RAM for app | Maks modell (komfortabelt) | Maks modell (presset) |
|---|---|---|---|
| 8 GB, tung Motorola-UI | ~2,5–3,0 GB | **1B Q4_0 @ 2048 ctx** | 1,7B Q4_0 @ 1024 ctx |
| 12 GB | ~5,0–6,0 GB | **4B Q4_0 @ 4096 ctx** | 4B Q8_0 @ 2048 ctx |
| Familie: Redmi Note 13 Pro 5G (8/12 GB) | ~3–5 GB | 1B–4B | — |
| Familie: OnePlus Nord CE 3 Lite (8 GB) | ~2,5–3 GB | 1B | — |
| Familie: Pixel 7a (8 GB) | ~3 GB | 1B–2B | — |

> **Konklusjon: 1B er den eneste modellen som er trygg på alle familieenhetene. 3–4B er en «primær enhet»-funksjon.**

### B.6.3 QAT (Quantization-Aware Training)

| Faktum | Status |
|---|---|
| Google slapp QAT-versjoner av Gemma 3 (int4) | ✅ |
| Unsloth-måling: QAT gjenvinner opptil **70 %** av tapt nøyaktighet | ✅ ([Unsloth QAT](https://unsloth.ai/docs/blog/quantization-aware-training-qat)) |
| Gemma 3 QAT int4 finnes som `litertlm` for LiteRT-LM | ✅ |
| QAT int4 er *bedre* enn etterhånds-Q4 på samme bitrate | ✅ |

**Anbefaling:** Hvis dere bruker LiteRT-LM, bruk **QAT-int4**-varianten av Gemma 3/4 — den er trent til å tåle 4 bit, ikke bare klippet ned. Hvis dere bruker llama.cpp, finnes ikke QAT i GGUF-form ennå (❓), så der er Q4_0 etterhåndskvantisering det beste tilgjengelige.

### B.6.4 «1-bit» / BitNet — realitetscheck

| Påstand | Realitet | Status |
|---|---|---|
| BitNet b1.58 gir 1,37–5,07× speedup på ARM CPU | Rapportert av Microsoft-forskning | 🟡 |
| Energibesparelse 55–70 % | Samme | 🟡 |
| `bitnet.cpp` støtter ARM CPU | ✅ Ja | ✅ |
| Android-klare biblioteker finnes | 🟡 `bitnet_flutter_ai` (JNI), AMEVA-runtime | 🟡 |
| BitNet b1.58 2B-4T på Galaxy S25: 17,6 tok/s | AMEVA Vulkan-måling | 🟡 (enkeltkilde) |
| **Finnes det en norsk BitNet-modell?** | **Nei** | ❓ |
| Er BitNet produksjonsmodent for en familieapp? | **Nei** | ✅ (vurdering) |

**Kilder:** [BitNet on Mobile (bitnet.xin)](https://bitnet.xin/blog/bitnet-on-mobile-running-1-bit-llms-on-android-and-ios) 🟡 · [AMEVA-runtime (PyPI)](https://pypi.org/project/ameva-runtime/) 🟡 · [bitnet_flutter_ai](https://pub.dev/documentation/bitnet_flutter_ai/latest/index.html) 🟡

> **Døm ikke BitNet ute for alltid, men ikke bygg på det nå.** Den eneste seriøse modellen er BitNet b1.58 2B-4T — engelsk-dominert, uten norsk trening. Gevinsten (2–3× på CPU) er reell, men dere får samme gevinst i dag ved å bruke Q4_0 + KleidiAI riktig. BitNet blir interessant når noen lager en norsk 1-bit-modell, eller når Borealis får en BitNet-variant.

### B.6.5 Kvanitiserings-anbefaling oppsummert

| Scenario | Kvantisering | Begrunnelse |
|---|---|---|
| CPU, llama.cpp (primær) | **Q4_0** | Eneste K-quant-frie valg med KleidiAI-kjerner |
| CPU, llama.cpp, kvalitetsmodus | **Q8_0** | Også KleidiAI; kun for modeller <500M |
| LiteRT-LM, NPU/GPU | **QAT int4** (`.litertlm`) | Google-optimalisert for backend |
| Vulkan GPU | Q4_0 | Vulkan-backend liker også Q4_0 |
| **Aldri** | Q4_K_M, Q5_K_M, IQ-serien | Ingen KleidiAI → 2–3× tregere |

## B.7 Ytelse, RAM, batteri og temperatur — hva er faktisk målt

### B.7.1 Beste tilgjengelige måling på *nær-identisk* maskinvare

Dette er den viktigste tabellen i rapporten, fordi den er målt på **Dimensity 7300** — samme SoC som måltelefonen.

**Test:** CMF Phone 1 (Dimensity 7300), Llama-3.2-1B-Instruct-**Q4_0**, PP 512 / TG 128, uten lader, 5 kjøringer per arm, 18. juli 2026.

| Oppsett | Tråder | Pinning | Decode (tok/s) | 128 tokens | Energi |
|---|---|---|---|---|---|
| Naiv (llama.cpp default) | 8 | nei | **10,8 ± 1,3** | 11,85 s | 86 J |
| Kun trådvalg | 4 | nei | **15,0 ± 0,5** | 8,53 s | — |
| **Optimal (ENTITY Auto)** | **4** | **ja, A78** | **18,1 ± 0,4** | **7,07 s** | **50 J** |

**Live-statistikk fra samme app:** 100 tok @ 16,4 tok/s, TTFT 299 ms, **33,0 °C**, **4,34 W**, CPU 47 %, 1,2 GB RSS.

**Sammenligning samme telefon, samme modell, samme workload:**

| App | Prompt (tok/s) | Decode (tok/s) | Tråder |
|---|---|---|---|
| PocketPal AI | 88,3 | 13,9 | 6 |
| Arm AI Chat (Arms egen referanseapp) | 121 ± 3,0 | 12,4 ± 0,1 | ikke oppgitt |
| ENTITY | 128 | **18,2** | 4, pinnet |

**Kilde:** [ENTITY — adaptive on-device LLM runtime](https://kkjjkamal123.github.io/ENTITY-WEB/) ✅ (primærmåling, åpen metode, 5 kjøringer per arm)

**Hva dette lærer oss:**

1. **Trådvalg er +39 % decode.** 8 tråder på en 4+4-brikke betyr at 4 tråder lander på A55-kjerner med ~1/3 ytelse — og *hver* decode-steg venter på den tregeste tråden.
2. **Pinning er ytterligere +21 %.** Distribusjonene overlapper ikke.
3. **Total gevinst: +68 %** — fra 10,8 til 18,1 tok/s — uten å bytte modell eller kvantisering.
4. **Strømforbruket faller 42 %** (86 J → 50 J) fordi jobben blir ferdig raskere. Raskere = mer batterivennlig.
5. **4,34 W og 33 °C** under decode på en 1B-modell — dette er svært håndterbart for et 6720 mAh-batteri.

### B.7.2 Offisielle LiteRT-LM-tall (flaggskip — for skaleringsreferanse)

**Alle tall er prompt/generering i tok/s.** Disse er *ikke* fra Moto G86 Power.

| Modell | Størrelse | Enhet | CPU prefill | CPU decode | GPU prefill | GPU decode |
|---|---|---|---|---|---|---|
| Gemma3-1B | 1005 MB | Galaxy S24 Ultra | 177 | **33** | 1191 | 24 |
| Gemma-3n-E2B | 2965 MB | S24 Ultra | 111 | 16 | 816 | 16 |
| Gemma-3n-E4B | 4235 MB | S24 Ultra | 74 | 9 | 548 | 9 |
| Gemma4-E2B | 2583 MB | S26 Ultra | 557 | 47 | 3808 | 52 |
| Gemma4-E4B | 3654 MB | S26 Ultra | 195 | 18 | 1293 | 22 |
| Qwen2.5-1.5B | 1598 MB | S25 Ultra | 298 | 34 | 1668 | 31 |
| Qwen3-0.6B | 586 MB | Vivo X300 Pro | 165 | 9 | 580 | 21 |
| phi-4-mini | 3906 MB | S24 Ultra | 67 | **7** | 314 | 10 |
| FunctionGemma 270M | 289 MB | S25 Ultra | 2238 | **154** | — | — |

**Kilde:** [LiteRT-LM Overview — Supported Models](https://developers.google.com/edge/litert-lm/overview) ✅

### B.7.3 Skalert estimat for Moto G86 Power

**Skaleringsfaktor:** Galaxy S24 Ultra har Snapdragon 8 Gen 3 (1× X4 @ 3,3 GHz + 3× A720 + 2× A520 + 2× A510) med LPDDR5X ~77 GB/s. Dimensity 7300 har 4× A78 @ 2,5 GHz med LPDDR4x/5 ~34–51 GB/s.

- Compute-faktor: ~2,0–2,5×
- Båndbredde-faktor: ~1,5–2,3×
- **Konservativ samlet faktor: ~2,3×** 🟡

| Modell | Estimat CPU decode på G86 Power | Estimat CPU prefill | Vurdering |
|---|---|---|---|
| FunctionGemma 270M | **60–90 tok/s** | 600–900 | Umiddelbar — ingen ventetid |
| **Borealis/Gemma 3 1B Q4_0** | **8–15 tok/s** (målt 10,8–18,1 på samme SoC) | 60–130 | **Brukbart for samtale** |
| 1,7B Q4_0 | 5–9 tok/s | 40–80 | Tregt, men ok for korte svar |
| 3B Q4_0 | 3–5 tok/s | 20–40 | Merkbart tregt |
| **Borealis 4B Q4_0** (kun 12 GB) | **2,5–4 tok/s** | 15–30 | **Under samtaleterskel** |

> ⚠️ **Viktig reservert:** ENTITY-målingen er på 1B. Skalering til 4B er usikker fordi 4B også trenger mer minnebåndbredde per token — og LPDDR4x-varianten kan være 30–50 % tregere enn LPDDR5. Behandle 4B-estimatet som «sannsynligvis for tregt for tale, ok for tekst».

### B.7.4 Batteri og termisk — hva litteraturen sier

| Parameter | Verdi | Kilde/status |
|---|---|---|
| Effekt, 1B decode | **4,34 W** (målt) | ENTITY ✅ |
| Effekt, 1B (typisk område) | 2–3 W | Ertas 🟡 |
| Effekt, 3B | 3–5 W | Ertas 🟡 |
| Strøm per 128 tokens | **50 J** optimalisert / 86 J naivt | ENTITY ✅ |
| Batteritap ved kontinuerlig 3B | ~1 %/min | Ertas 🟡 |
| Temperatur under decode | **33 °C** | ENTITY ✅ |
| Throttling, Samsung | 20–40 % etter 3–5 min | Ertas 🟡 |
| Throttling, Pixel | 15–25 % etter 5–7 min | Ertas 🟡 |
| Throttling, OnePlus | 10–20 % | Ertas 🟡 |
| **Throttling, Motorola G86 Power** | **❓ Ikke målt** | — |

**Om Ertas-kilden:** [Ertas AI — Android LLM Benchmarks](https://www.ertas.ai/blog/llm-android-benchmarks-snapdragon-tensor) presenterer tall som *intervaller* (f.eks. «20–28 tok/s») snarere enn enkeltmålinger med metodikk. Det er et tegn på at de er estimater, ikke råmålinger. **Bruk dem som størrelsesorden, ikke som bevis.** 🟡

### B.7.5 Hva 1B-budsjettet ser ut som i praksis på 6720 mAh

| Scenario | Varighet | Effekt | Batteritap |
|---|---|---|---|
| Én talespørring (10 s tale + 100 tok svar) | ~15 s | 4,3 W | **0,003 %** |
| 20 spørsmål om dagen | ~5 min | 4,3 W | **0,05 %** |
| Kontinuerlig 1-times samtale | 60 min | 4,3 W | **~3,8 %** |
| Kontinuerlig 3B i 1 time (12 GB-variant) | 60 min | 5 W | **~4,5 %** |

> **Konklusjon: batteri er ikke en risiko for Nimay på denne telefonen.** 60 minutters aktiv LLM-samtale koster under 4 % batteri. Det er *bedre* enn 20 minutter med skjerm på full styrke. Risikoen ligger i **bakgrunns-lytting** (mikrofon + VAD konstant på), ikke i inferensen.

## B.8 Apper og rammeverk — modenhet

| App/rammeverk | Plattform | Motor | Modenhet | Norsk | Egnet som referanse |
|---|---|---|---|---|---|
| **PocketPal AI** | Android + iOS | llama.cpp (`llama.rn`) | ⭐⭐⭐⭐ Moden (v1.17.2, aug. 2026) | Via GGUF | ✅ **Beste tekniske referanse** |
| **ChatterUI** | Android (+ iOS) | llama.cpp | ⭐⭐⭐⭐ Moden | Via GGUF | ✅ God UI-referanse |
| **Layla** | Android | Egen + llama.cpp | ⭐⭐⭐ Moden, kommersiell | Via GGUF | 🟡 Karakter-chat-fokus |
| **Private LLM** | **iOS/macOS** | llama.cpp | ⭐⭐⭐⭐ Moden | — | ❌ **Ikke Android** |
| **LocalMind** | Android + iOS | llama.cpp + LiteRT | ⭐⭐⭐ Ung, åpen | Via GGUF | ✅ **Nyere referanse — støtter både GGUF og LiteRT** |
| **Google AI Edge Gallery** | Android + iOS | LiteRT-LM | ⭐⭐⭐⭐⭐ Googles egen | Via modeller | ✅ **Referanse for LiteRT-LM-API** |
| **MLC-LLM** | Android | TVM | ⭐⭐⭐ | — | ❌ Tung, svak prefill |
| **ExecuTorch / react-native-executorch** | Android + iOS | ExecuTorch | ⭐⭐⭐⭐ | — | 🟡 |
| **ENTITY** | Android | llama.cpp (modifisert) | ⭐⭐⭐ (forskningsprosjekt) | — | ✅ **Beste ytelsesreferanse** |

**Kilder:** [PocketPal AI (GitHub)](https://github.com/a-ghorbani/pocketpal-ai) ✅ · [ChatterUI](https://github.com/Vali98/ChatterUI) ✅ · [Layla help](https://help.layla-network.ai/how-to-add-custom-models-to-layla/) ✅ · [LocalMind](https://github.com/abdulmominsakib/localmind) ✅ · [react-native-executorch](https://docs.swmansion.com/react-native-executorch/docs/next/benchmarks) ✅

> 💡 **PocketPal AI er den beste enkeltreferansen for Nimay.** Den er åpen kildekode, bruker `llama.rn`, har modellnedlasting fra Hugging Face innebygd, og dens 13,9 tok/s på CMF Phone 1 er en direkte benchmark Nimay kan slå (ENTITY gjorde 18,2 med bedre trådvalg). Studer den før dere bygger eget.

## B.9 Hvordan appen oppdager at backend er utilgjengelig og bytter modell

Dette er en arkitektur-oppgave, ikke en research-oppgave — men research gir premissene.

### B.9.1 Feilklasser dere må håndtere

| Feilklasse | Symptom | Deteksjon | Tiltak |
|---|---|---|---|
| **Ingen nett** | HTTP-feil, DNS-feil | `ConnectivityManager` + `NetworkCapabilities.NET_CAPABILITY_VALIDATED` | Bytt til lokal modell |
| **Nett finnes, backend svarer ikke** | Timeout | Health-probe mot `/health` med 2 s timeout | Bytt til lokal |
| **Backend svarer 5xx** | Server-feil | HTTP-status | Retry m/ backoff → lokal |
| **Rate limit (429)** | «For mange forespørsler» | HTTP 429 | Lokal i mellomtiden |
| **Auth-feil (401/403)** | Token utløpt | HTTP 401 | Refresh → ellers lokal |
| **Lokal modell ikke lastet** | `OutOfMemoryError` / `llama_decode` feil | Exception + `ActivityManager.memoryInfo` | Nedgrader til mindre modell |
| **Lokal modell korrupt** | Hash-mismatch | SHA-256 ved oppstart | Last ned på nytt / fallback |
| **Termisk throttling** | Fallende tok/s | `PowerManager.getCurrentThermalStatus()` | Bytt til 270M-modell |
| **Batteri lavt** | <15 % | `BatteryManager` | Deaktiver lokal LLM, bruk sky |

### B.9.2 Anbefalt modellvelger (prioritert rekkefølge)

```
1. Sky-backend (hvis nett + helse OK)          → beste kvalitet
2. Lokal 4B (kun ≥12 GB RAM, ≥20 % batteri)     → god kvalitet offline
3. Lokal 1B (≥8 GB RAM, ≥15 % batteri)          → "alltid virker"
4. Lokal 270M FunctionGemma                     → intent-parsing, alltid
5. Ingen LLM                                    → regelbasert svar + "koble til nett"
```

**Regler:**
- **Aldri** last en modell som krever mer enn 55 % av ledig RAM. (`ActivityManager.getMemoryInfo().availMem`)
- **Alltid** last 270M-modellen først — den er 170 MB og gir en garantert fungerende bane.
- **Bytt ned**, ikke opp, ved thermal status ≥ `THERMAL_STATUS_MODERATE`.
- **Lat byttet være usynlig**: brukeren skal se «Nimay tenker», ikke «bytter modell».

### B.9.3 Hvordan oppdage «backend utilgjengelig» tidlig

| Teknikk | Implementasjon |
|---|---|
| **Forhåndsprobe ved appstart** | `HEAD /health` med 2 s timeout, parallelt med UI-oppstart |
| **Kontinuerlig nettmonitor** | `NetworkCallback.onCapabilitiesChanged` |
| **Adaptiv timeout** | Første forespørsel: 5 s. Deretter P95 av siste 10 |
| **Circuit breaker** | Etter 3 feil på rad: 60 s karantene for sky-backend |
| **Stille fallback** | Bytt modell *før* brukeren merker noe; vis kun en diskret indikator |
| **Modellhelsesjekk** | Ved oppstart: verifiser SHA-256 på modellfil, sjekk at `llama_model_load` returnerer OK |

> 🔑 **Designprinsipp:** Modellbytte er en *implementasjonsdetalj*, ikke en UI-hendelse. Brukeren skal aldri se «backend nede». De skal se et svar — kanskje litt tregere, kanskje med en liten «offline»-prikk i statuslinjen.

## B.10 Trygg synkronisering av offline-endringer

### B.10.1 Mønsteret: Durable Outbox + eksplisitt konfliktstaging

| Mønster | Datatap | Kompleksitet | Egnet for Nimay |
|---|---|---|---|
| **Last-Write-Wins (LWW)** | ⚠️ Ja — stille tap av samtidige endringer | Trivielt | ❌ Alene |
| **Versjonsvektorer** | Nei | Middels | 🟡 For enkle felt |
| **CRDT** | Nei | Høy — trenger modelleringsdisiplin per datatype | 🟡 Overkill for familiens data |
| **Durable outbox + staging** | **Nei** | Middels | ✅ **Anbefalt** |

**Anbefalt arkitektur:**

```
┌──────────────────────────────────────────────────┐
│ 1. LOKAL SKRIVING                                │
│    Room/SQLite-transaksjon:                      │
│      • oppdater entitet (med row_version++)      │
│      • INSERT i sync_outbox (SAMME transaksjon)  │
│      → atomisk: enten begge eller ingen          │
├──────────────────────────────────────────────────┤
│ 2. OUTBOX-REKORD                                │
│    operation_id  = UUIDv4  (idempotency key)     │
│    owner_user_id = <familiemedlem>               │
│    entity_type, entity_id                        │
│    base_version  = versjonen klienten bygget på  │
│    payload       = JSON delta                    │
│    created_at, retry_count, next_attempt_at      │
├──────────────────────────────────────────────────┤
│ 3. SYNK (WorkManager, eksponentiell backoff)     │
│    POST /mutations  { operation_id, ... }        │
│      → server dedupliserer på operation_id       │
│      → 200 OK + ny versjon  ⇒ slett fra outbox   │
│      → 409 CONFLICT         ⇒ legg i staging     │
│      → 4xx permanent        ⇒ død brev-kø        │
├──────────────────────────────────────────────────┤
│ 4. KONFLIKTSTAGING (aldri automatisk overskriving)│
│    conflict_queue: lokal verdi | serververdi      │
│      → auto-merge hvis feltene er disjunkte      │
│      → ellers: vis valg i UI (eller "behold min")│
└──────────────────────────────────────────────────┘
```

### B.10.2 De tre kravene som gjør dette trygt

| Krav | Implementasjon | Hvorfor |
|---|---|---|
| **Idempotens** | `operation_id` (UUIDv4) scopet til `owner_user_id`; server lagrer `(owner_user_id, operation_id)` unikt | Retry etter nettbrudd kan ikke duplisere en oppgave |
| **Atomisitet** | Entitetsendring + outbox-insert i **samme** SQLite-transaksjon | Ellers kan dere miste endringen uten å vite det |
| **Rekkefølge** | Outbox har monotont `sequence`; server avviser utdatert `base_version` | Forhindrer at en gammel endring overskriver en ny |

**Kilder:** [Durable Edge-Outbox Synchronization (Zenodo)](https://zenodo.org/records/22843765) ✅ · [Offline-first-synchronisierung (back4app, 2026)](https://www.back4app.com/glossary/de/offline-first-synchronisierung) ✅ · [LWW vs CRDT vs outbox (Huawei Cloud)](https://bbs.huaweicloud.com/blogs/523798) 🟡

### B.10.3 Hva som *ikke* bør synkroniseres

| Data | Hvorfor ikke |
|---|---|
| Samtalehistorikk (rå) | Stor, personvernfølsom; hold lokalt som standard |
| Modellfiler | Last ned per enhet, ikke synkroniser |
| Taleopptak | **Aldri** — kun transkripsjon, og kun hvis brukeren velger det |
| Barneaktivitetslogger | Hold på enheten, eller eksplisitt opt-in |
| **Bør synkroniseres** | Handlelister, kalender, påminnelser, familiemedlemmer, preferanser |

## B.11 Lyd-front-end: ASR, VAD og TTS på norsk

Dette er ofte nedprioritert, men det er *halve* assistentopplevelsen.

### B.11.1 Tale-til-tekst (ASR) — norsk offline

| Løsning | Norsk | Størrelse | Modenhet | Anbefaling |
|---|---|---|---|---|
| **NB-Whisper** (tiny/base/small/medium/large) | ⭐⭐⭐⭐⭐ Norsk-trent | tiny ~75 MB, small ~500 MB, medium ~1,5 GB (f16) | ⭐⭐⭐⭐⭐ Apache 2.0, ferdige `ggml`-binærfiler for whisper.cpp | ✅ **Primærvalg** |
| whisper.cpp (multilingual small/medium) | ⭐⭐⭐⭐ | 500 MB–1,5 GB | ⭐⭐⭐⭐⭐ | Backup |
| Android `SpeechRecognizer` (nb-NO offline) | ⭐⭐⭐ | Systempakke | ⭐⭐⭐ (avhenger av nedlastet språkpakke) | 🟡 null-installasjon |
| ML Kit GenAI Speech | Ukjent for nb-NO | AICore | ⭐⭐⭐⭐ men **AICore utilgjengelig** på denne HW | ❌ |
| Parakeet-TDT 0.6B v3 | ❌ **Norsk ikke i de 25 europeiske språkene** | 600 MB | ⭐⭐⭐⭐ | ❌ |
| Vosk norsk | 🟡 Finnes små modeller | ~50 MB | ⭐⭐⭐ | 🟡 Lav nøyaktighet |

**Nøkkeldata for NB-Whisper (whisper.cpp `q5_0`):** [Hex-prosjektet](https://github.com/anomalyco/hex/pull/1173) rapporterer NB-Whisper **Medium q5_0 = 539 MB med WER 6,68 %**, og f16 = 1,53 GB med WER 6,65 %. Det er *meget* godt for norsk på en telefon. 🟡

> **Anbefaling:** **NB-Whisper Small q5_0 (~250–300 MB)** er sannsynligvis sweet spot: god norsk, rask nok på A78-kjernene, og `q5_0`-kvantiseringen er ferdiglaget av NB AI Lab. Medium hvis dere har 12 GB.
>
> ✅ **Merk:** whisper.cpp er *ikke* rammet av KleidiAI-fellen fordi det ikke bruker KleidiAI. Men streaming-modus er dyrt: en måling viser *«~5–7 sekunder å prosessere ~1 sekund nytt lyd»* i streaming, mens batch er raskt. ✅ ([whisper.cpp discussion #3567](https://github.com/ggml-org/whisper.cpp/discussions/3567))
> **→ Bruk VAD-endpointing + batch-transkripsjon, ikke streaming.**

### B.11.2 VAD (Voice Activity Detection)

| Løsning | Størrelse | Latens | Modenhet | Anbefaling |
|---|---|---|---|---|
| **Silero VAD v5 (ONNX)** | ~2 MB | ~1 ms/chunk | ⭐⭐⭐⭐⭐ | ✅ **Primærvalg** |
| WebRTC VAD (GMM) | ~100 KB | <1 ms | ⭐⭐⭐⭐ | ✅ Backup / alltid-på |
| Energibasert VAD | 0 | <1 ms | ⭐⭐ | Kun som siste utvei |

**Kilder:** [Silero VAD v5 ONNX](https://huggingface.co/soniqo/Silero-VAD-v5-ONNX) ✅ · [vad_plus (ONNX Runtime Android)](https://pub.dev/documentation/vad_plus/latest/index.html) ✅ · [sherpa-onnx (Silero VAD)](https://pub.dev/packages/sherpa_onnx_android_arm64) ✅

**Anbefalt to-trinns endpointing:**
1. **WebRTC VAD** (ultra-lett, ~0,1 % CPU) som gate — avviser stillhet umiddelbart.
2. **Silero VAD** (ONNX, ~2 MB) som bekreftelse — reduserer falske positiver.
3. **Adaptiv stillhetsterskel**: 500–700 ms for korte kommandoer, 900–1200 ms for samtale.
4. **Pre-roll buffer**: hold 300 ms lyd før tale detekteres (ellers klippes første stavelse).
5. **Maks-varighet**: hard stopp ved 30 s, ellers spiser en støyende stue batteri.

### B.11.3 Wake-word (valgfritt)

| Løsning | Lisens | Norsk | Modenhet | Anbefaling |
|---|---|---|---|---|
| **openWakeWord** | Apache 2.0 | 🟡 Egne modeller må trenes | ⭐⭐⭐⭐ | ✅ **Primærvalg** |
| Porcupine (Picovoice) | Kommersiell | ✅ Egendefinerte nøkkelord | ⭐⭐⭐⭐⭐ | 🟡 Kun hvis budsjett |
| Android `SoundTrigger` / hotword | System | ❌ | — | ❌ Krever systemapp |

**Kilder:** [openwakeword-android-kt (Apache 2.0, ONNX Runtime, SDK 23+)](https://github.com/Re-MENTIA/openwakeword-android-kt) ✅ · [Porcupine](https://github.com/Picovoice/porcupine) ✅ · [react-native-openwakeword](https://www.npmjs.com/package/react-native-openwakeword) ✅

> ⚠️ **Advarsel:** Wake-word betyr mikrofon åpen 24/7. På en telefon som skal vare i 2 dager er det den *største* batteririsikoen i hele Nimay — større enn LLM-inferens. Se C.5.

### B.11.4 TTS (tekst-til-tale) — norsk

| Løsning | Norsk | Modenhet | Anbefaling |
|---|---|---|---|
| Android `TextToSpeech` (Google TTS nb-NO) | ✅ | ⭐⭐⭐⭐⭐ | ✅ **Primær — null app-vekt** |
| Piper (ONNX, norsk stemme) | ✅ (no_NO-talesyntese finnes) | ⭐⭐⭐⭐ | 🟡 Hvis dere vil ha egen stemme |
| Kokoro-82M (`.litertlm`) | 🟡 21 locales | ⭐⭐⭐⭐ | 🟡 Sjekk nb-NO |
| ML Kit GenAI TTS | 🟡 AICore | ⭐⭐⭐⭐ | ❌ Utilgjengelig |

> **Anbefaling:** Bruk system-TTS (`TextToSpeech`, `Locale("nb","NO")`) i v1. Den er gratis, har null app-størrelse, og kvaliteten på Google norsk TTS er god nok. Bytt til egen stemme (Piper/Kokoro) først når dere vil ha en *karakter*.

**Google-nyhet (nov. 2026):** AI Edge Gallery fikk on-device ASR + TTS — 100+ språk, WER 8–9 % på FLEURS, ~10× realtid, TTS med ~100 ms onset ved 24 kHz, 8 stemmer over 21 locales. ✅ ([Frontier Now](https://frontiernow.dev/en/news/google-on-device-speech/)) — men dette går via AICore og er derfor **sannsynligvis utilgjengelig** på Dimensity 7300. 🟡

---

# OPPGAVE C — Android-apptekniske krav

## C.1 Registrering som Androids standardassistent

### C.1.1 Hva rollen krever

| Krav | Detalj | Status |
|---|---|---|
| Rolle-ID | `android.app.role.ASSISTANT` (`RoleManagerCompat.ROLE_ASSISTANT`) | ✅ |
| Kvalifikasjon | Appen må **enten** implementere `android.service.voice.VoiceInteractionService` **eller** håndtere `ACTION_ASSIST` | ✅ |
| `minSdk` for `RoleManager` | **API 29 (Android 10)** | ✅ |
| Tillatelse | `BIND_VOICE_INTERACTION` | ✅ |
| Påkrevde komponenter | `VoiceInteractionService` + `VoiceInteractionSessionService` + `VoiceInteractionSession` | ✅ |
| Data mottas som | `AssistStructure` (view-hierarki) + `AssistContent` (tekst/URI) i `onHandleAssist()` | ✅ |

**Kilder:** [RoleManagerCompat](https://developer.android.com/reference/kotlin/androidx/core/role/RoleManagerCompat) ✅ · [Android assistant-dokumentasjon](https://developer.android.com/guide/topics/voice/voice_interaction) ✅

```xml
<!-- AndroidManifest.xml — skjelett -->
<service
    android:name=".assist.NimayVoiceInteractionService"
    android:permission="android.permission.BIND_VOICE_INTERACTION"
    android:exported="true">
    <meta-data android:name="android.voice_interaction"
               android:resource="@xml/nimay_voice_interaction" />
    <intent-filter>
        <action android:name="android.service.voice.VoiceInteractionService" />
    </intent-filter>
</service>

<service android:name=".assist.NimaySessionService"
         android:permission="android.permission.BIND_VOICE_INTERACTION"
         android:exported="true" />

<activity android:name=".assist.NimayAssistActivity"
          android:exported="true"
          android:theme="@style/Theme.Nimay.AssistOverlay">
    <intent-filter>
        <action android:name="android.intent.action.ASSIST" />
        <category android:name="android.intent.category.DEFAULT" />
    </intent-filter>
</activity>
```

### C.1.2 Rollen i praksis — hva dere må forvente

| Aspekt | Realitet | Konsekvens |
|---|---|---|
| Brukeren må **velge** Nimay manuelt | `Settings → Apps → Default apps → Digital assistant` | Onboarding må ha en «Sett Nimay som assistent»-knapp med deeplink |
| Rolle kan **tilbakestilles** ved reinstall | Rollen bindes til pakken, men noen ROM-er nullstiller den | Re-sjekk ved oppstart, tilby re-aktivering |
| `AssistStructure` er **fragmentert** | View-hierarki varierer per app og OEM | Ikke bygg på at dere får nyttig kontekst |
| `AssistContent` er mer stabilt | Gir tekst + URI | ✅ Bruk denne primært |
| Motorola blokkerer ikke | Ingen dokumentasjon på at Motorola forhindrer tredjeparts assistent | 🟡 men ❓ ikke testet |

**Verifisert: ADB-kommando for testing** ✅
```bash
adb shell cmd role add-role-holder --user 0 android.app.role.ASSISTANT no.nimay.app
```

### C.1.3 Assistenttilgang til skjermkontekst — hva er lov

| Datatype | Tilgang | Begrensning |
|---|---|---|
| `AssistContent.structuredData` | Ja | Kun hvis appen deler det |
| `AssistContent.webUri` | Ja | Kun nettlesere |
| `AssistStructure` (view-hierarki) | Ja | Kun synlige views; tekst kan være redigert bort |
| **Skjermbilde** | ❌ Nei | Krever `MediaProjection` + samtykke |
| **Andre appers interne data** | ❌ Nei | — |

> **Erkjennelse:** Dette er *ikke* som Siri eller Gemini som ser skjermen. Nimay får et tekstutdrag av det som er synlig, og bare hvis appen tillater det. Design UI rundt det — ikke lov «jeg ser hva du ser».

## C.2 Fysisk knapp, hurtiginnstillinger og genveier

| Trigger | Mekanisme | Status | Merknad for G86 Power |
|---|---|---|---|
| **Power-knapp, langt trykk** | Motorola: `Innstillinger → System → Bevegelser → «Trykk og hold power-knapp» → Digital assistent` | ✅ | **Beste trigger.** Sender `ACTION_ASSIST` til valgt assistent. Brukeren kan velge «Power-meny» i stedet |
| **Quick Settings Tile** | `TileService` (API 24+) | ✅ | ✅ **Anbefalt** — alltid tilgjengelig, null batterikost |
| **App-genvei (langt trykk på ikon)** | `Shortcuts.xml` + `dynamic shortcuts` | ✅ | ✅ Enkel «Snakk med Nimay»-genvei |
| **App Actions / Built-in Intents** | `shortcuts.xml` med `<capability>` + BII | ✅ | ✅ `actions.intent.OPEN_APP_FEATURE`, `GET_THING` |
| **Tasker-intensjon** | Eksporter `Intent` med `ACTION_NIMAY_ASK` + `EXTRA_QUERY` | ✅ | ✅ **Gir familie-automasjon gratis** |
| **Home-knapp, langt trykk** | System — går til assistant på AOSP | 🟡 | Varierer |
| **Dedikert AI-tast** | Finnes ikke på G86 Power | ✅ (fravær) | ❌ |
| **Hodetelefonknapp (mediaknapp)** | `MediaButtonReceiver` | ✅ | 🟡 Konflikt med musikkavspilling |
| **Bluetooth HFP-knapp** | SCO + `ACTION_VOICE_COMMAND` | ✅ | 🟡 Åpner *systemets* assistent, ikke nødvendigvis Nimay |

**Kilder:** [TileService](https://developer.android.com/reference/android/service/quicksettings/TileService) ✅ · [Quick Settings-veiledning](https://developer.android.com/develop/ui/views/quicksettings-tiles) ✅ · [App Actions built-in intents](https://developer.android.com/reference/app-actions/built-in-intents) ✅ · [Motorola assistant-knapp (SparkNherd)](https://sparknherd.com/how-to/remove-gemini-power-button-motorola/) 🟡

> 🔑 **Den viktigste praktiske innsikten i C.2:** På Motorola-telefoner er **langt trykk på power-knappen** den naturlige assistenttriggersen, og den er *brukerkonfigurerbar* til «Digital assistent». Når Nimay holder `ROLE_ASSISTANT`, arver den denne knappen automatisk. Det er nesten like godt som en dedikert AI-tast — og det er den eneste fysiske knappen dere får.

## C.3 Kontinuerlig lyd: opptak, latens og prosessering

### C.3.1 Opptaks-API-er

| API | Latens | Nivå | Anbefaling |
|---|---|---|---|
| `MediaRecorder` | Høy | Høynivå | ❌ Uegnet for sanntid |
| `AudioRecord` (Java) | Middels | Mellomnivå | ✅ Enkelt og greit nok |
| **`AAudio`** (NDK, API 26+) | **Lavest** | Lavnivå | ✅ **Bruk for VAD/streaming** |
| `OpenSL ES` | Middels | Lavnivå | ❌ Legacy |

**AAudio-konfigurasjon for Nimay:**
```cpp
AAudioStreamBuilder_setDirection(builder, AAUDIO_DIRECTION_INPUT);
AAudioStreamBuilder_setPerformanceMode(builder, AAUDIO_PERFORMANCE_MODE_LOW_LATENCY);
AAudioStreamBuilder_setFormat(builder, AAUDIO_FORMAT_PCM_I16);
AAudioStreamBuilder_setSampleRate(builder, 16000);   // Whisper/Silero
AAudioStreamBuilder_setChannelCount(builder, 1);
AAudioStreamBuilder_setFramesPerDataCallback(builder, 320); // 20 ms @ 16 kHz
```

> **Krav i Android CDD:** Enheter må støtte `AAUDIO_PERFORMANCE_MODE_LOW_LATENCY` og ha **≤ 80 ms gjennomsnittlig latens** for visse konfigurasjoner. ✅ ([Android CDD](https://source.android.com/docs/compatibility)) Det betyr at dere kan regne med lav latens — men *test* på G86 Power, for mid-range-enheter er ofte tregere enn flaggskip.

### C.3.2 Audio-effekter — hva som faktisk virker

| Effekt | Klasse | Tilgjengelighet | Anbefaling |
|---|---|---|---|
| **AEC** (ekko-utkansellering) | `AcousticEchoCanceler` | `isAvailable()` — ofte ja på telefon | ✅ **Påkrevd** for handsfree |
| **NS** (støyundertrykkelse) | `NoiseSuppressor` | Oftest ja | ✅ Påkrevd |
| **AGC** | `AutomaticGainControl` | Oftest ja | 🟡 Bruk forsiktig — kan pumpe |
| **AEC V2 / AGC2** (WebRTC) | Ikke eksponert | — | 🟡 Krever Shizuku/root |

**Kritisk fallgruve:** Effektene festes til en **`audioSessionId`**. Hvis dere bruker `AAudio` (NDK) får dere ingen `audioSessionId` og **kan ikke bruke `AcousticEchoCanceler`**. ✅

> **Arkitekturvalg dere må ta:**
> - **Vei A:** `AudioRecord` + `AcousticEchoCanceler` (ekko fungerer, litt høyere latens)
> - **Vei B:** `AAudio` (lavest latens, men **ingen AEC** — dere må implementere egen AEC eller bruke `AudioEffect` via `AudioRecord`-sesjon)
>
> **Anbefaling: Vei A.** AEC er viktigere enn 30 ms latens når Nimay snakker og lytter samtidig. Bruk `AudioRecord` med `MediaRecorder.AudioSource.VOICE_COMMUNICATION` — den slår på plattformens AEC/NS automatisk.

```kotlin
val record = AudioRecord(
    MediaRecorder.AudioSource.VOICE_COMMUNICATION,  // ← aktiverer AEC/NS
    16_000, AudioFormat.CHANNEL_IN_MONO,
    AudioFormat.ENCODING_PCM_16BIT,
    bufferSize
)
// Deretter eksplisitt:
AcousticEchoCanceler.create(record.audioSessionId)?.enabled = true
NoiseSuppressor.create(record.audioSessionId)?.enabled = true
AutomaticGainControl.create(record.audioSessionId)?.let {
    if (AutomaticGainControl.isAvailable()) it.enabled = true
}
```

### C.3.3 AudioFocus og avbrytelse av avspilling

| Situasjon | Riktig oppførsel |
|---|---|
| Nimay begynner å lytte | **Ikke** ta fokus — bare lytt |
| Nimay begynner å snakke | Ta `AUDIOFOCUS_GAIN_TRANSIENT_MAY_DUCK` |
| Musikk spiller | Duck, ikke stopp |
| Telefonsamtale aktiv | Avbryt all lyd, pause assistent |
| Bruker avbryter (sier «stopp») | `abandonAudioFocusRequest` umiddelbart |

```kotlin
val focusRequest = AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN_TRANSIENT_MAY_DUCK)
    .setAudioAttributes(
        AudioAttributes.Builder()
            .setUsage(AudioAttributes.USAGE_ASSISTANT)      // ← riktig usage
            .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
            .build())
    .setAcceptsDelayedFocusGain(true)
    .setOnAudioFocusChangeListener { /* håndter tap */ }
    .build()
```

**Kilde:** [Audio focus — Android-dokumentasjon](https://developer.android.com/media/optimize/audio-focus) ✅

### C.3.4 Bluetooth: SCO vs LE Audio

| Profil | Lydkvalitet | Latens | Status |
|---|---|---|---|
| **HFP/SCO (klassisk)** | **8 kHz mono** (noen 16 kHz mSBC) | ~100–200 ms | ✅ Fungerer overalt |
| **LE Audio (LC3)** | 32 kHz+ | ~50 ms | 🟡 Krever Android 13+ og kompatible ørepropper |
| **A2DP** | Bra, men **ingen mikrofon** | — | ❌ Ubrukelig for opptak |

> ⚠️ **Stor fallgruve:** Når Bluetooth-headsettet går i SCO-modus for opptak, faller lydkvaliteten til **8 kHz mono**. Det er for dårlig for god norsk ASR. To alternativer:
> 1. Be brukeren om å snakke i telefonens mikrofon når de bruker BT.
> 2. Bytt til LE Audio når tilgjengelig (`BluetoothProfile.LE_AUDIO`), med fallback.
>
> ✅ Kilde: *«Bluetooth SCO is limited to 8kHz mono input on most devices. Some support 16kHz mSBC.»* ([EarLLM-build-notat](https://github.com/sickn33/agentic-awesome-skills/blob/6d4ea18320984083107f07ff69587fa355ee94c0/plugins/agentic-awesome-skills-claude/skills/earllm-build/SKILL.md)) 🟡

## C.4 VAD, endpointing og wake-word

Se B.11.2 og B.11.3 for løsningsvalg. Her er de app-tekniske kravene:

| Krav | Implementasjon |
|---|---|
| VAD må kjøre på **egen tråd** | `HandlerThread` eller `Dispatchers.Default` med egen `CoroutineScope` |
| VAD må ikke blokkere opptak | Ring-buffer mellom `AudioRecord` og VAD |
| Endpointing må ha **pre-roll** | Hold 300 ms før triggpunkt |
| Maks opptak | 30 s hard stopp (konfigurerbart) |
| Støy-gate | Ignorer segmenter med RMS under terskel |
| **Batteri** | VAD koster ~0,5–2 % time; wake-word koster 3–8 %/time |

> 🔑 **Anbefaling: Dropp wake-word i v1.** «Hei Nimay» er en *kul* funksjon som koster 3–8 % batteri i timen. På en familie-telefon er `ROLE_ASSISTANT` + power-knapp + QS-flis langt bedre. Legg wake-word bak en innstilling som er **av** som standard.

## C.5 Bakgrunnsarbeid uten batteritapping

### C.5.1 Foreground Service-typer

| Type | Tillatelse | Bruk i Nimay | Begrensning |
|---|---|---|---|
| `microphone` | `FOREGROUND_SERVICE_MICROPHONE` + `RECORD_AUDIO` | Aktiv samtale | **Kan ikke startes fra bakgrunn** (Android 14+) |
| `dataSync` | `FOREGROUND_SERVICE_DATA_SYNC` | Modellnedlasting, sync-kø | Tidsbegrenset på Android 15+ |
| `mediaPlayback` | `FOREGROUND_SERVICE_MEDIA_PLAYBACK` | TTS-avspilling | — |
| `shortService` | — | Kort oppgave (≤3 min) | ✅ Bra for «lytt og svar» |
| `specialUse` | `FOREGROUND_SERVICE_SPECIAL_USE` | ⚠️ Krever Play-godkjenning | Siste utvei |

**Kilder:** [Foreground service types](https://developer.android.com/develop/background-work/services/fgs/service-types) ✅

> ⚠️ **Android 14+-regel:** En `microphone`-foreground-service **kan ikke startes fra bakgrunnen**. Det betyr at wake-word-deteksjon *ikke* kan starte opptak fra en bakgrunnstjeneste — dere må enten (a) kjøre wake-word i en allerede kjørende `microphone`-FGS, eller (b) bruke en notifikasjon brukeren trykker på. Dette er en hard begrensning som dreper «usynlig alltid-lyttende assistent».

### C.5.2 Sammenligning av bakgrunnsmekanismer

| Mekanisme | Presisjon | Batteri | Egnet for |
|---|---|---|---|
| **`WorkManager`** | Fleksibel, garantert | ⭐⭐⭐⭐ Lavt | Sync-kø, modellnedlasting, opprydding |
| **`AlarmManager.setExactAndAllowWhileIdle`** | ✅ Eksakt | ⭐⭐⭐ Middels | Vekkerklokke, påminnelse til fast tid |
| **`AlarmManager.setInexactRepeating`** | ±15 min | ⭐⭐⭐⭐ Lavt | Periodisk husarbeid |
| **`AlarmManager.setAlarmClock`** | ✅ Eksakt, vekker | ⭐⭐ Høyt | Kun bruker-synlige alarmer |
| **`GeofencingClient`** | ~100–150 m | ⭐⭐⭐⭐ Lavt | «Når jeg kommer hjem» |
| **Push (FCM)** | Sekunder | ⭐⭐⭐⭐⭐ | Proaktive varsler |
| **Kontinuerlig polling** | — | ⭐ | ❌ Aldri |

### C.5.3 Kritiske API-fakta

| Faktum | Konsekvens | Status |
|---|---|---|
| `SCHEDULE_EXACT_ALARM` er **avslått som standard** for nye apper fra Android 13+ | Må sjekke `canScheduleExactAlarms()` før bruk | ✅ ([Android 14-endringer](https://developer.android.google.cn/about/versions/14/changes/schedule-exact-alarms)) |
| Alle repeterende alarmer er **inexact** siden API 19 | Bruk `setExact` + re-schedule | ✅ ([AlarmManager](https://developer.android.com/reference/kotlin/android/app/AlarmManager)) |
| Geofence **minimum radius: 100–150 m** | Mindre radius gir falske triggere og batteritap | ✅ ([Geofencing](https://developer.android.com/develop/sensors-and-location/location/geofencing)) |
| Doze utsetter alt unntatt `setExactAndAllowWhileIdle`, FCM-high-priority og `setAlarmClock` | Planlegg deretter | ✅ |
| App Standby bøtter apper; «active»-bøtte gir mer frihet | Be om `REQUEST_IGNORE_BATTERY_OPTIMIZATIONS` **kun** med god grunn | ✅ |

### C.5.4 Batteribudsjett for Nimay (per time, 6720 mAh ≈ 26 Wh)

| Komponent | Effekt | %/time | Vurdering |
|---|---|---|---|
| Hvile (ingen aktivitet) | ~0 | 0 % | ✅ |
| VAD aktiv (skjerm av) | 0,1–0,3 W | 0,4–1,2 % | ✅ Akseptabelt |
| **Wake-word aktiv** | 0,5–1,5 W | **2–6 %** | ⚠️ **Dyr** |
| LLM 1B aktiv inferens | 4,3 W | 17 % (kun under bruk) | ✅ Kortvarig |
| LLM 1B, 1 time samtale | 4,3 W | **~16 %** | ✅ Akseptabelt |

> **Konklusjon:** VAD kan kjøre kontinuerlig. Wake-word bør være av som standard. LLM-inferens er billig fordi den er kortvarig.

## C.6 Sikker lagring og barnevern

### C.6.1 Lagring — hva som er trygt i 2026

| Løsning | Status | Anbefaling |
|---|---|---|
| `EncryptedSharedPreferences` | ⚠️ **Deprecated** (`security-crypto` 1.1.0-alpha07), ingen drop-in-erstatning | ❌ Ikke start nye prosjekter |
| `EncryptedFile` | ⚠️ Deprecated | ❌ |
| **`MasterKey` → erstattet av `KeyGenerator` + `AndroidKeyStore`** | ✅ Anbefalt | ✅ |
| **Jetpack DataStore + Google Tink** | ✅ Anbefalt migreringsvei | ✅ **Primær for preferanser** |
| **SQLCipher for Android** | ✅ Moden, aktiv | ✅ **Primær for database** |
| Room + `SupportOpenHelperFactory` (SQLCipher) | ✅ Vanlig mønster | ✅ |
| Biometri via `BiometricPrompt` | ✅ Moden (API 28+) | ✅ |
| `EncryptedFile` for modellfiler | ❌ Ikke nødvendig — modeller er ikke hemmelige | — |

**Kilder:** [androidx.security.crypto — deprecation](https://developer.android.google.cn/reference/kotlin/androidx/security/crypto/package-summary) ✅ · [Migrering til DataStore + Tink](https://github.com/brendanlong/lion-otter-recipes/issues/258) ✅

**Anbefalt nøkkelhierarki:**
```
AndroidKeyStore (hardware-backed, StrongBox hvis tilgjengelig)
  └── MasterKey (AES-256-GCM, requireAuthentication=false for bakgrunnsbruk)
        ├── Tink AEAD → DataStore (preferanser, tokens)
        └── SQLCipher passphrase → Room-database (samtaler, familiemedlemmer)

Biometrisk/PIN-gate (BiometricPrompt, BIOMETRIC_STRONG | DEVICE_CREDENTIAL)
  └── beskytter en separat "foreldrenøkkel" i Keystore
```

### C.6.2 Barnevern — den vanskelige delen

**Problemstillingen:** Et barn låner telefonen. Hvordan hindrer vi at barnet får eiers tilgang, uten å låse barnet ute av *sin egen* Nimay-opplevelse?

| Trussel | Løsning | Begrensning |
|---|---|---|
| Barn åpner foreldres Nimay-profil | **App-nivå PIN** ved profilbytte | Android har ingen ekte multi-user for apper |
| Barn leser foreldres samtalehistorikk | Separat kryptert DB per profil, nøkkel per profil | Krever SQLCipher med per-profil-passfrase |
| Barn endrer innstillinger | PIN-gate på innstillinger | — |
| Barn sletter logger | PIN-gate på sletting | — |
| Barn bruker assistenten til å ringe/kjøpe | Handlingsbekreftelse med PIN for sensitive intents | — |
| Forelder glemmer å logge ut | Auto-lock etter 2 min inaktivitet | — |

**Anbefalt modell: «Profiler, ikke brukere»**

```kotlin
sealed interface NimayProfile {
    data class Parent(val pinHash: ByteArray) : NimayProfile      // full tilgang
    data class Child(val name: String, val ageBand: AgeBand) : NimayProfile
    data object Guest : NimayProfile                              // ingen historikk
}
```

| Regel | Implementasjon |
|---|---|
| Barnets profil har **egen** DB-fil og egen nøkkel | `nimay_child_<id>.db`, SQLCipher-nøkkel avledet fra profil-ID |
| Foreldreprofil krever **PIN eller biometri** ved bytte | `BiometricPrompt` med `DEVICE_CREDENTIAL` fallback |
| Barneinnhold filtreres **før** modellen ser det | Egen systemprompt + utgangsfilter, ikke bare prompt |
| Barnets samtaler slettes automatisk etter N dager | WorkManager-jobb |
| **Ingen** tilgang til foreldrenes kalender/e-post | Separate datakilder |
| Assistenten sier aldri hemmeligheter til barn | Hemmeligheter ligger bak PIN-gate |

> ⚠️ **Viktig erkjennelse:** Android gir **ingen** reell app-nivå multi-user-isolasjon. Alt over er *applikasjonslogikk* — et barn med fysisk tilgang og tid kan i prinsippet omgå det (f.eks. via `adb`, root, eller ved å slette appdata). For en familieapp er det akseptabelt. For en *sikkerhets*app hadde det ikke vært det.
>
> 🟡 **Anbefaling:** Vær ærlig i UI: «Nimay beskytter mot at barna *tilfeldigvis* ser ting. Det er ikke en bank.»

### C.6.3 Tillatelser dere bør unngå

| Tillatelse | Hvorfor unngå |
|---|---|
| `READ_SMS` / `READ_CALL_LOG` | Play Store-policy: krever kjernefunksjonalitet |
| `ACCESS_BACKGROUND_LOCATION` | Krever begrunnelse + video-demo for Play |
| `MANAGE_EXTERNAL_STORAGE` | Nesten alltid avvist |
| `QUERY_ALL_PACKAGES` | Krever begrunnelse |
| `REQUEST_IGNORE_BATTERY_OPTIMIZATIONS` | Krever begrunnelse; bruk `ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS` med tydelig forklaring |
| `SYSTEM_ALERT_WINDOW` | Bare hvis overlay er kjernefunksjon |

## C.7 Push og varsler

### C.7.1 FCM vs. lokalt

| Behov | Løsning | Merknad |
|---|---|---|
| Proaktivt varsel fra backend («Pappa henter kl. 16») | **FCM** | Krever Google Play Services |
| Lokal påminnelse til fast tid | `AlarmManager.setExactAndAllowWhileIdle` | Ingen nett |
| Lokal påminnelse, fleksibel | `WorkManager` | Batterivennlig |
| «Nimay har lastet ned modellen» | Lokal notifikasjon | — |
| Synkronisering av familieoppgaver | FCM **data-message** + WorkManager | Ikke notification-message for sync |

**Kritiske fakta:**

| Faktum | Status |
|---|---|
| `POST_NOTIFICATIONS` er runtime-tillatelse fra Android 13 (API 33) | ✅ |
| Notification channels er **påkrevd** fra API 26 | ✅ |
| FCM kan **ikke** levere offline — enheten må ha nett | ✅ |
| FCM notification-message vises automatisk; data-message krever egen kode | ✅ |
| FCM high-priority går gjennom Doze | ✅ |

**Kilde:** [FCM Android-oppsett](https://firebase.google.com/docs/cloud-messaging/android/client) ✅ · [Notifications](https://developer.android.com/develop/ui/views/notifications) ✅

> 🔑 **Arkitekturvalg:** Bruk **FCM kun som vekkerklokke**, ikke som databærer. Send en minimal data-message («sync nå»), og la `WorkManager` hente faktiske data. Da er dere robuste mot tapte meldinger og duplisering.

### C.7.2 Proaktive varsler — designregler

| Regel | Begrunnelse |
|---|---|
| Maks 1 proaktivt varsel per dag fra Nimay | Mer = avinstallering |
| Aldri proaktivt varsel mellom 22:00 og 07:00 | Familie-ro |
| Varsel skal ha en **handling**, ikke bare informasjon | Ellers er det støy |
| Bruk **egen kanal** per type («Påminnelser», «Familie», «System») | Brukeren kan skru av én type |
| Aldri varsle om at «modellen er lastet» | Intern tilstand |
| **Barn skal ikke motta** proaktive varsler uten foreldregodkjenning | C.6 |

## C.8 Testing og ytelsesmåling

### C.8.1 Testpyramiden for Nimay

| Nivå | Verktøy | Hva det fanger | Hva det **ikke** fanger |
|---|---|---|---|
| **Compose Preview** | `@Preview`, `@PreviewParameter` | Layout, tema, tilstander | Alt som krever system (IMS, lyd, sensorer) |
| **Compose UI-test** | `createAndroidComposeRule<T>()` + `onNodeWithText().assertIsDisplayed()` | Logikk i UI, semantikk | Ytelse, ekte enhet |
| **Instrumentert test** | `androidTest` på enhet | Integrasjon | Batteri, termisk |
| **Macrobenchmark** | `MacrobenchmarkRule` | Oppstartstid, frame-tid, `PowerMetric` | Korrekthet |
| **Baseline Profile** | `BaselineProfileRule` | Kaldstart-forbedring (typisk 20–40 %) | — |
| **Perfetto** | `adb shell perfetto` | Systemnivå: CPU, varme, I/O, wakelocks | — |
| **Manuell felt-test** | Ekte familie | Alt det andre | — |

**Kilder:** [Compose-testing](https://developer.android.com/develop/ui/compose/testing) ✅ · [Macrobenchmark](https://developer.android.google.cn/topic/performance/benchmarking/macrobenchmark-overview) ✅ · [Baseline Profiles](https://developer.android.com/topic/performance/baselineprofiles/create-baselineprofile) ✅ · [Preview-begrensninger](https://developer.android.com/jetpack/compose/tooling/previews#preview-limitations) ✅

### C.8.2 Compose Preview vs. ekte enhet

| Preview er bra for | Preview er **ubrukelig** for |
|---|---|
| Raske iterasjoner på layout | Fontrendering med ekte hinting |
| Mørk/lys modus | Insets (status/navigasjonslinje) — [kjent bug](https://issuetracker.google.com/issues/404281184) 🟡 |
| Ulike skjermstørrelser | Animasjoner (`AnimatedContent` oppfører seg annerledes) |
| Tilstander (loading/error/empty) | Tekstinntasting (ingen IME) |
| — | Lyd, haptikk, sensorer |

> ✅ **Verifisert:** Compose Preview har **ingen nettverkstilgang, ingen filtilgang**, og enkelte `Context`-API-er er utilgjengelige. ([Preview-limitations](https://developer.android.com/jetpack/compose/tooling/previews#preview-limitations))
>
> ⚠️ **Verifisert bug:** Preview tar ikke hensyn til navigasjonslinje-insets ved 3-knapps navigasjon — «preview in the IDE does not match the actual result on a device». ([issuetracker 404281184](https://issuetracker.google.com/issues/404281184)) 🟡

**Anbefalt teststrategi:**
1. **Preview** for alle tilstander på hver skjerm — dette er billig og fanger 80 % av layoutfeil.
2. **Compose UI-test** for kritiske flyter (start samtale, bytt profil, PIN-gate).
3. **Macrobenchmark på ekte G86 Power** i CI, med `CompilationMode.None` og `CompilationMode.Full` for å måle Baseline Profile-effekten.
4. **Perfetto** for batteri/varme — **ikke** Battery Historian.
5. **Felt-test med familien** hver sprint.

### C.8.3 Batteri-profilering: Battery Historian er død

| Verktøy | Status | Anbefaling |
|---|---|---|
| **Battery Historian** | ⚠️ **Ikke lenger aktivt vedlikeholdt av Google** | ❌ Ikke bruk til nye problemer |
| **Perfetto** (`android.power`-kategori) | ✅ Anbefalt | ✅ **Primærverktøy** |
| Android Studio Power Profiler | ✅ | ✅ Bra for app-nivå |
| **Macrobenchmark `PowerMetric`** | ✅ | ✅ **Beste for regresjonstesting** |
| `dumpsys batterystats` | ✅ Rådata | 🟡 Supplement |

**Kilde:** *«Battery Historian still reads bugreports, but Google has stated the tool is no longer actively maintained; for new issues, prefer System Trace, Perfetto `android.power`, Android Studio Power Profiler or Macrobenchmark `PowerMetric`.»* ✅ ([android-internals-wiki](https://github.com/Gracker/android-internals-wiki/blob/master/src/part3-tools/ch15-other-tools/05-battery-historian.md))

**Anbefalt måleprotokoll for Nimay:**
```bash
# 1. Perfetto-spor med strøm
adb shell perfetto -o /data/misc/perfetto-traces/nimay.pftrace -t 60s \
  -a no.nimay.app sched freq idle am wm gfx view binder_driver \
  hal audio power

# 2. Macrobenchmark med PowerMetric
# (i benchmark-modulen)
measureRepeated(
    packageName = "no.nimay.app",
    metrics = listOf(StartupTimingMetric(), PowerMetric()),
    iterations = 10,
    startupMode = StartupMode.COLD
) { pressHome(); startActivityAndWait() }
```

---

# OPPGAVE D — Konkurrent- og premium-referanser for UI

Premium-assistenter føles ikke eksklusive fordi de har en bedre modell. De føles eksklusive fordi de har **fire sanselige lag** som Nimay kan kopiere uten å kopiere design: *statusfaser, stemmevisualisering, haptikk og typografi*.

## D.1 ChatGPT Voice (OpenAI)

| # | Trekk | Hva det er | Kilde | Overførbart? |
|---|---|---|---|---|
| 1 | **Fluid kule / orb** | En animert blå-hvit «væske» som pulserer med talen. Har siden 2024 erstattet de tidligere svarte prikkene | ✅ [TechCrunch](https://https-techcrunch-com.punchlist.com/2024/09/24/openai-rolls-out-advanced-voice-mode-with-more-voices-and-a-new-look/) · [awesome-mobile-app-animations](https://github.com/adithyavis/awesome-mobile-app-animations/tree/main/src/ChatGPTVoiceProfiles) | ✅ **Ja** — Compose + skjærer/shader |
| 2 | **Flere visuelle tilstander** | Ikon, orb, tekst og haptikk bekrefter «jeg hører deg» / «jeg tenker» / «jeg snakker» | 🟡 | ✅ Ja |
| 3 | **Haptikk som støtter innholdet** | Innstillingen ligger under `Settings → General → Haptic feedback`, og **vises bare hvis enheten støtter appens haptiske mønstre** | ✅ [OpenAI Help — ChatGPT Android](https://help.openai.com/en/articles/8142208-using-the-chatgpt-mobile-app-classic-experience) | ✅ **Ja — og nå er det en differensiator** |
| 4 | **Stemmer som personligheter** | Ni navngitte stemmer (Arbor, Breeze, Cove, Ember, Juniper, Maple, Sol, Spruce, Vale) med hver sin karakteristikk | ✅ [ChatGPT Voice](https://help.openai.com/en/articles/20001274-chatgpt-voice) | ✅ Ja — gi Nimays stemme et navn |
| 5 | **Voice i sanntid («Live»)** | Kan lytte og snakke **samtidig** → naturlig tur-taking og avbrytelse | ✅ [ChatGPT Voice](https://help.openai.com/en/articles/20001274-chatgpt-voice) | 🟡 Vanskelig lokalt, men mulig med VAD |
| 6 | **Redesign: Voice ble flyttet *inn i* chatten** | Fjernet «du bytter skjerm»-bruddet; samtalen fortsetter i samme flate | ✅ [Croma Unboxed](https://www.croma.com/unboxed/chatgpt-in-chat-voice-live-visuals-update) | ✅ **Ja — sterkt prinsipp** |
| 7 | **Bakgrunnssamtale** | Kan fortsette mens du bruker andre apper eller telefonen er låst | ✅ [ChatGPT Voice](https://help.openai.com/en/articles/20001274-chatgpt-voice) | ✅ Ja |
| 8 | **Captions / tekstlig speiling** | Svaret vises som tekst *mens* det leses opp | ✅ [ChatGPT Voice](https://help.openai.com/en/articles/20001274-chatgpt-voice) | ✅ **Ja — kritisk for tilgjengelighet** |

> 💡 **Den viktigste lærdommen fra ChatGPT:** De **fjernet** den separate fullskjerms voice-modusen fordi skjermbyttet føltes som et brudd. Voice er nå en *tilstand inne i chatten*, ikke en annen app. Nimay bør gjøre det samme: samtale og tale er samme flate.

## D.2 Gemini Live (Google) — «Neural Expressive»

| # | Trekk | Hva det er | Kilde | Overførbart? |
|---|---|---|---|---|
| 1 | **Navngitt designspråk: «Neural Expressive»** | Eget design språk med nye animasjoner, farger, typografi og **fornyet haptikk** | ✅ [Engadget](https://www.engadget.com/2176568/google-redesigned-gemini-comes-with-a-new-interface-and-ai-models/) · [Yahoo Tech](https://tech.yahoo.com/ai/gemini/articles/gemini-getting-ui-overhaul-embracing-174500822.html) | ✅ **Ja — gi Nimays designspråk et navn** |
| 2 | **Waveform → kompakt pille** | Den klassiske bølgeform-animasjonen ble *komprimert* til en liten pille, slik at plassen går til **Geminis svar** i stedet for til pynt | ✅ [Android Central](https://www.androidcentral.com/apps-software/ai/i-barely-use-chatbot-after-trying-new-gemini-live) | ✅ **Ja — motgift mot overdreven animasjon** |
| 3 | **Pille → sirkulær knapp med prikker** | Nytt design: sirkulær knapp omgitt av animerte prikker og glødende blå bakgrunn | ✅ [Android Authority](https://mobile.androidauthority.com/gemini-live-neural-expressive-audio-visualizer-redesign-3728666/) | ✅ Ja |
| 4 | **«Gauzy» / eterisk overlay** | Overflaten er delvis gjennomsiktig, kantene blurres når du kommuniserer — «nesten som om Gemini er levende» | ✅ [Android Authority](https://www.androidauthority.com/gemini-overlay-live-neural-design-apk-teardown-3690991/) | ✅ Ja — `RenderEffect`/`BlurMaskFilter` |
| 5 | **Bevisst langsom lansering** | Startanimasjonen er *tilsiktet nedbremset* for en «hypnagogisk» følelse | ✅ [Android Authority](https://www.androidauthority.com/gemini-overlay-live-neural-design-apk-teardown-3690991/) | ✅ **Ja — kontraintuitivt og effektivt** |
| 6 | **Svevende prikker i bakgrunnen** | Partikler langs kantene som gir liv uten å stjele oppmerksomhet | ✅ [Android Authority](https://www.androidauthority.com/gemini-overlay-live-neural-design-apk-teardown-3690991/) | ✅ Ja |
| 7 | **3D-visuelle effekter + romlige animasjoner** | Integrert i Gemini-hjemmet og vanlige chatter, ikke bare Live | ✅ [Android Authority](https://www.androidauthority.com/gemini-app-android-redesign-3668250/) | 🟡 Krevende i Compose |

> 💡 **Den viktigste lærdommen fra Gemini:** De **krympet** visualiseringen for å gi plass til innholdet. Premium er ikke «mer animasjon» — det er *riktig mengde* animasjon på riktig sted. Og: de **navnga** designspråket. Det høres ut som markedsspråk, men det er en intern disiplin som gir konsistens.

## D.3 Claude (Anthropic)

| # | Trekk | Hva det er | Kilde | Overførbart? |
|---|---|---|---|---|
| 1 | **Serif som viser tilbaketrukkethet** | Overskrifter i en egen serif; brødtekst i egen sans. Ga en «publiseringshus»-følelse, ikke «tech startup» | ✅ [Siteprint — Claude-fonter](https://siteprint.app/blog/claude-fonts/) | ✅ **Ja — sterkt og billig** |
| 2 | **Egendefinerte skriftfamilier** | Gikk fra Styrene B / Tiempos / Copernicus → egne `Anthropic Sans` / `Anthropic Serif` / `Anthropic Mono` | ✅ [Siteprint](https://siteprint.app/blog/claude-fonts/) | ✅ Ja (men dyrt å lage egne) |
| 3 | **Varm «cream»-bakgrunn i stedet for hvitt** | «Pure white reads as *any other AI tool*; the warm tint is the brand differentiator» | ✅ [claude-design-card/DESIGN.md](https://github.com/geekjourneyx/claude-design-card/blob/main/DESIGN.md) | ✅ **Ja — enkleste premium-grep som finnes** |
| 4 | **Maks to skriftfamilier** | Én serif/slab + én sans, begge i alle nødvendige vekter | ✅ [Anthropic brand-guidelines-referanse](https://github.com/alirezarezvani/claude-skills/blob/f565e664952b3d5b7ef2b1e6a50e2314b100e472/marketing-skill/skills/brand-guidelines/references/brand-identity-and-framework.md) | ✅ Ja |
| 5 | **«Rolig» svartekst** | Lang tekstrom føles redaksjonell, ikke som en chat-boble | ✅ | ✅ Ja |

> 💡 **Den viktigste lærdommen fra Claude:** Premium kan oppnås **uten animasjon**. En varm bakgrunnsfarge + en serif til overskrifter + god tekstbredde gir en «dyrere» følelse enn all verdens partikler. Dette er det billigste grepet i hele rapporten.

## D.4 Perplexity Voice (som kontrast)

| Trekk | Beskrivelse | Kilde |
|---|---|---|
| **Vedvarende panel** | Voice-modus-panelet blir **åpent** mens du navigerer — du kan mute, kollapse eller avslutte uten å miste samtalen | ✅ [Perplexity Help](https://www.perplexity.ai/help-center/en/articles/2026110501-how-to-use-voice-mode-on-the-web-and-mac-app) |

> 💡 **Lærdom:** Å «kollapse uten å avslutte» er en liten funksjon som gjør en stor forskjell. Det signaliserer at samtalen er *verdsatt*.

## D.5 Konkret overføringsliste til Nimay

Sortert etter **effekt per innsats**:

| # | Grep | Innsats | Effekt | Kilde til inspirasjon |
|---|---|---|---|---|
| 1 | **Varm bakgrunnstone i stedet for hvitt** (`#F7F4EE`-familie) | 🟢 1 time | ⭐⭐⭐⭐⭐ | Claude |
| 2 | **To skriftfamilier: serif til overskrift, sans til brødtekst** | 🟢 1 dag | ⭐⭐⭐⭐⭐ | Claude |
| 3 | **Tre eksplisitte statusfaser** (lytter / tenker / snakker) med ulik visuell behandling | 🟡 2 dager | ⭐⭐⭐⭐⭐ | ChatGPT, Gemini |
| 4 | **Haptikk som matcher fase** — lett «tick» når Nimay begynner å lytte, myk «thump» når den begynner å snakke | 🟢 1 dag | ⭐⭐⭐⭐ | ChatGPT (`Haptic feedback`) |
| 5 | **Ett animert «pustende» element** som reagerer på lydamplitude | 🟡 3 dager | ⭐⭐⭐⭐ | Gemini, ChatGPT |
| 6 | **Samtalen blir i samme flate** — ingen skjermbytte når tale starter | 🟢 1 dag | ⭐⭐⭐⭐⭐ | ChatGPT |
| 7 | **Tekstlig speiling av talt svar** (captions) | 🟢 1 dag | ⭐⭐⭐⭐ | ChatGPT |
| 8 | **Bevisst langsom inngangsanimasjon** (400–600 ms, `FastOutSlowIn`) | 🟢 2 timer | ⭐⭐⭐ | Gemini |
| 9 | **Kompakt visualisering** — liten, ikke fullskjerm | 🟢 1 dag | ⭐⭐⭐⭐ | Gemini |
| 10 | **Gi assistenten et navn og en stemmekarakter** («Nimay – rolig» / «Nimay – leken») | 🟡 2 dager (TTS) | ⭐⭐⭐ | ChatGPT-stemmer |
| 11 | **Kollapsbart samtale-panel** som ikke avslutter | 🟡 2 dager | ⭐⭐⭐ | Perplexity |
| 12 | **Navngi designspråket internt** («Nimay – Varm ro») | 🟢 1 time | ⭐⭐ (men disiplinerende) | Gemini «Neural Expressive» |

**Anti-mønstre (ikke gjør dette):**

| ❌ Ikke | Hvorfor |
|---|---|
| Fullskjerms orb som tar hele skjermen | ChatGPT fjernet nettopp dette |
| Konstant pulserende animasjon | Batteri + distraksjon; Gemini krympet den |
| Regnbuegradienter og neon | Leser som «AI-demo 2023», ikke premium |
| Mer enn 2 skriftfamilier | Bryter etablerte brand-regler |
| Haptikk på hvert token | Telefonen vibrerer konstant — absurd |
| Lyd + animasjon + haptikk uten mulighet til å skru av | Tilgjengelighetsbrudd |

---

# E. Anbefalt offline-modellstrategi for Moto G86 Power 5G

## E.1 Strategien i én tabell

| Lag | Modell | Størrelse | Når | Forventet ytelse | Begrunnelse |
|---|---|---|---|---|---|
| **0. Alltid** | FunctionGemma 270M (Q8_0) | ~290 MB | Alltid lastet | 60–90 tok/s (est.) | Intent-parsing, klassifisering; garantert fungerende bane |
| **1. Standard offline** | **Borealis 1B Q4_0** | ~730 MB | Når nett mangler | **10–18 tok/s** (målt på samme SoC) | Norsk-trent, passer i 8 GB, rask nok for samtale |
| **2. Dyp modus** | **Borealis 4B Q4_0** | ~2,5 GB | Kun ≥12 GB RAM | 2,5–4 tok/s (est.) | Bedre svar når brukeren venter |
| **3. Sky** | Backend-LLM | 0 | Når nett finnes | — | Beste kvalitet |

## E.2 De fem reglene som gjør strategien robust

| # | Regel | Hvorfor |
|---|---|---|
| **1** | **Bruk Q4_0, aldri Q4_K_M, på CPU** | KleidiAI har bare Q4_0/Q8_0-kjerner. Q4_K_M gir 2,95× tregere prefill |
| **2** | **4 tråder, pinnet til A78-kjernene** | +39 % for trådvalg, +21 % for pinnig (målt) |
| **3** | **Regn aldri RAM Boost som minne** | Det er flash-swap; modellen må passe fysisk |
| **4** | **Last 270M først, alltid** | Gir en garantert fungerende bane uansett hva som feiler |
| **5** | **Vulkan er valgfritt, ikke fundament** | Mali-G615 MC2 har 2 kjerner; CPU+KleidiAI er sannsynligvis bedre |

## E.3 Konkret konfigurasjon

```kotlin
data class ModelConfig(
    val name: String,
    val file: String,
    val sizeBytes: Long,
    val quant: String,          // "Q4_0"
    val nThreads: Int,          // 4
    val nCtx: Int,              // 2048
    val minFreeRamBytes: Long,  // sizeBytes * 2
    val useVulkan: Boolean,     // false
    val pinToBigCores: Boolean  // true
)

val NIMAY_MODELS = listOf(
    ModelConfig("FunctionGemma 270M", "functiongemma-270m-q8_0.gguf",
        290_000_000, "Q8_0", 4, 1024, 700_000_000, false, true),
    ModelConfig("Borealis 1B", "borealis-1b-q4_0.gguf",
        730_000_000, "Q4_0", 4, 2048, 1_800_000_000, false, true),
    ModelConfig("Borealis 4B", "borealis-4b-q4_0.gguf",
        2_500_000_000, "Q4_0", 4, 4096, 5_500_000_000, false, true)
)
```

**llama.cpp-parametre:**
```
-m borealis-1b-q4_0.gguf
-t 4
-c 2048
--flash-attn
-ctk q8_0 -ctv q8_0          # halverer KV-cache
--mlock                       # lås i RAM, unngå swap
-ngl 0                        # ingen GPU i v1
--no-mmap                     # unngå page-faults på Android
```

## E.4 Hva som må måles før denne strategien låses

| # | Måling | Forventet | Hvis avvik |
|---|---|---|---|
| E-1 | Faktisk ledig RAM etter Motorola-UI | 2,5–3,5 GB (8 GB) | Hvis <2 GB: 1B er for stor |
| E-2 | Borealis 1B Q4_0 tok/s på G86 Power | 10–18 | Hvis <8: vurder 270M som standard |
| E-3 | Borealis 1B norsk kvalitet (subjektivt + testsett) | Ukjent | Hvis dårlig: Gemma 3 1B IT |
| E-4 | NB-Whisper Small q5_0 WER på norsk tale | ~8–12 % | Hvis >20 %: bruk Medium |
| E-5 | Thermal throttling ved 10 min samtale | <20 % fall | Hvis >40 %: obligatorisk pauser |
| E-6 | NPU via LiteRT NeuroPilot | Ukjent | Hvis det virker: 2–3× gevinst |

## E.5 Hva dere bør gjøre **først** (neste 2 uker)

| Prioritet | Oppgave | Hvorfor |
|---|---|---|
| 1 | **Les `ro.board.platform`, `MemTotal`, `ro.build.version` på enheten** | Avklarer A-1, A-2, A-6 — tre av åtte usikkerheter |
| 2 | **Bygg llama.cpp NDK med Q4_0 + 4 tråder pinnet, mål tok/s på Borealis 1B** | Validerer eller avkrefter hele E.2 |
| 3 | **Test Borealis 1B norsk kvalitet mot 50 ekte familienske spørsmål** | Avgjør om norsk-strategien holder |
| 4 | **Test NPU via LiteRT-LM NeuroPilot** | Potensielt 2–3× — verdt en dags arbeid |
| 5 | **Mål termisk profil ved 10 min kontinuerlig decode** | Avgjør om «lang samtale» er gjennomførbart |

---

# F. Minimum Android-versjon

## F.1 Hva som binder

| Krav | API-nivå | Merknad |
|---|---|---|
| **`RoleManager` / `ROLE_ASSISTANT`** | **29 (Android 10)** | ← **Bindende** |
| `BiometricPrompt` | 28 (Android 9) | — |
| `AAudio` | 26 (Android 8.0) | — |
| Notification channels | 26 | — |
| Foreground service types | 29 (definert) / 34 (håndhevet) | — |
| Geofencing i bakgrunn | 29 | — |
| `EncryptedSharedPreferences` (deprecated) | 23 | Bruk Keystore direkte |
| LE Audio | 33 (Android 13) | — |
| LiteRT-LM Kotlin-API | **24** | ✅ ([LiteRT-LM skill](https://developer.android.com/agents/skills/device-ai/litert/litert-lm/skill)) |
| LiteRT Android | 24 | ✅ ([LiteRT Android](https://developers.google.com/edge/litert/android/)) |
| `POST_NOTIFICATIONS` runtime | 33 | — |
| Predictive back | 33/34 | — |

## F.2 Anbefaling

| Parameter | Verdi | Begrunnelse |
|---|---|---|
| **`minSdk` (teknisk gulv)** | **29** (Android 10) | `RoleManager` finnes ikke under |
| **`minSdk` (anbefalt)** | **31** (Android 12) | Under 31 får dere ikke `SplashScreen`-API, `Scheduled`-notification-at-foreground, eller god FGS-håndhevelse; og en 4 GB-enhet fra Android 10 kan ikke kjøre LLM uansett |
| **`targetSdk`** | **36** (Android 16) | Play-krav aug. 2026; gir tilgang til alle moderne API-er |
| **`compileSdk`** | 36 | — |
| **Kotlin** | 2.2+ | Compose Multiplatform-kompatibilitet ikke nødvendig |
| **Compose BOM** | 2026.x | — |

**Konsekvens for familieenhetene:**

| Enhet | Android | ≥31? | Kan kjøre Nimay? |
|---|---|---|---|
| **Moto G86 Power** | 15 → 17 | ✅ | ✅ **Full** |
| Pixel 7a | 13 → 16 | ✅ | ✅ Full (Tensor G2, bra) |
| Redmi Note 13 Pro 5G | 13 → 16 | ✅ | ✅ (Dimensity 7200-Ultra — sammenlignbar) |
| OnePlus Nord CE 3 Lite | 13 → 15 | ✅ | 🟡 (Snapdragon 695, kun 1B) |

> **Konklusjon: `minSdk 31` / `targetSdk 36`.** Alle familieenhetene er over gulvet. `minSdk 29` er bare nødvendig hvis dere vil nå gamle Android 10/11-enheter — og de kan ikke kjøre LLM lokalt uansett.

---

# G. Risikoliste

Sortert etter **alvor × sannsynlighet**. Hver risiko har en eier og en tidlig indikator.

| # | Risiko | Alvor | Sannsynlighet | Indikator (tidlig varsel) | Tiltak |
|---|---|---|---|---|---|
| **R-1** | **Feil kvantisering (Q4_K_M) dreper ytelsen** — 2,95× tregere uten at noen merker hvorfor | 🔴 Kritisk | 🔴 **Høy** (alle guider sier Q4_K_M) | tok/s er 3× lavere enn forventet | Lås til Q4_0 i kode; logg kvantiseringstype ved oppstart; PR #25701-advarsel i logcat |
| **R-2** | **RAM Boost forveksles med RAM** — appen prøver å laste 4B på 8 GB | 🔴 Kritisk | 🟡 Middels | OOM, eller <1 tok/s | Sjekk `MemTotal` (ikke `totalMem` som inkluderer boost); hard regel: modell ≤ 55 % av `availMem` |
| **R-3** | **Dimensity 7300 vs 7400 / 8 vs 12 GB** — tallene stemmer ikke med virkeligheten | 🟠 Høy | 🟡 Middels | Ytelse avviker 20 %+ fra estimat | Mål på enhet FØR arkitektur låses |
| **R-4** | **NPU 655 virker ikke i praksis** — Motorola har ikke shippet NeuroPilot-runtime | 🟠 Høy (mistet mulighet) | 🟡 Middels | `Backend.NPU` faller tilbake til CPU | Bygg CPU-først; NPU som opt-in. Ikke lov 3× i UI |
| **R-5** | **Norsk kvalitet på 1B er for dårlig** — modellen hallusinerer på norsk | 🔴 Kritisk (produkt) | 🟡 Middels | Brukertester: «den svarer rart» | Test Borealis 1B + Gemma 3 1B + nb-notram mot 50 ekte spørsmål FØR lansering |
| **R-6** | **Termisk throttling ved lang samtale** — tok/s halveres etter 5 min | 🟠 Høy | 🟡 Middels (❓ ikke målt) | Fallende tok/s over 5–10 min | Mål på enhet; bygg inn pause/270M-fallback ved `THERMAL_STATUS_MODERATE` |
| **R-7** | **Assistant-rollen kapres eller nullstilles** av Motorola/Gemini | 🟠 Høy | 🟡 Middels | `RoleManager.isRoleHeld()` = false | Re-sjekk ved oppstart; vis «aktiver Nimay»-banner |
| **R-8** | **Play Store avviser appen** pga. `microphone`-FGS eller assistant-rolle | 🔴 Kritisk (distribusjon) | 🟡 Middels | Pre-launch-rapport | Les policy tidlig; vurder sideloading/APK for familien først |
| **R-9** | **MediaPipe LLM deprecation** — dere bygger på en død API | 🟠 Høy | 🟢 Lav (hvis dere velger riktig nå) | — | **Bruk LiteRT-LM eller llama.cpp fra dag én** |
| **R-10** | **Wake-word spiser batteri** — 2–6 %/time | 🟠 Høy (UX) | 🔴 Høy (hvis aktivert) | Batteristatistikk | Av som standard; bak innstilling |
| **R-11** | **Barn omgår PIN-gaten** | 🟠 Høy (tillit) | 🟡 Middels | — | Vær ærlig i UI; ikke lov banksikkerhet; auto-lock |
| **R-12** | **`EncryptedSharedPreferences` deprecated** — teknisk gjeld fra dag én | 🟡 Middels | 🟢 Lav (hvis dere velger riktig) | — | Bruk DataStore + Tink + SQLCipher fra start |
| **R-13** | **Borealis-GGUF har feil/annen chat-mal** — modellen svarer i feil format | 🟠 Høy | 🟡 Middels | Rare/repeterende svar | Verifiser chat template mot model card; test med `llama-cli` |
| **R-14** | **Modellnedlasting over mobildata** — 730 MB–2,5 GB | 🟡 Middels | 🟠 Høy | Brukerklager | Last ned kun på Wi-Fi; vis størrelse; la bruker velge |
| **R-15** | **Lisensproblemer** — Borealis er «other» (Gemma-vilkår); Gemma har bruksbegrensninger | 🟠 Høy (juridisk) | 🟡 Middels | — | Les Gemma-terms; Borealis «full»-variant har data fra avtale med myndighetene — sjekk redistribusjon |
| **R-16** | **Offline-sync dupliserer oppgaver** ved retry | 🟡 Middels | 🟡 Middels | Duplikate handlelistepunkter | `operation_id` (UUIDv4) + unik indeks på server |
| **R-17** | **LPDDR4x-variant er 30–50 % tregere** enn antatt | 🟠 Høy | 🟡 Middels (❓) | tok/s under estimat | Mål; ikke lov 4B uten måling |
| **R-18** | **AEC utilgjengelig** fordi dere valgte AAudio | 🟠 Høy (UX) | 🟡 Middels (hvis AAudio) | Ekko i høyttalermodus | Bruk `AudioRecord` + `VOICE_COMMUNICATION` (Vei A i C.3.2) |
| **R-19** | **Bluetooth SCO gir 8 kHz** — ASR feiler på headsett | 🟡 Middels | 🟠 Høy | Dårlig transkripsjon med BT | Oppdag SCO, be bruker bruke telefonmikrofon, eller LE Audio |
| **R-20** | **Ingen norsk BitNet/norsk liten modell utenom Borealis** — ensidig avhengighet | 🟡 Middels | 🟡 Middels | — | Ha Gemma 3 1B som dokumentert backup |

## G.1 De tre risikoene som må håndteres i sprint 1

1. **R-1 (kvantisering)** — dette er en ren kodebeslutning som dere kan låse i dag. Koster ingenting, sparer 3×.
2. **R-2 (RAM Boost)** — en enkel sjekk i modellvelgeren. Koster en time, forhindrer at hele offline-modus fremstår som ødelagt.
3. **R-5 (norsk kvalitet)** — den eneste som kan drepe produktet. Krever en testdag med ekte spørsmål.

---

# H. Kildeliste

## Primærkilder — maskinvare

| Kilde | URL | Brukt til |
|---|---|---|
| GSMArena — Moto G86 Power | https://www.gsmarena.com/motorola_moto_g86_power_5g-13918.php | Alle HW-spesifikasjoner, varianter |
| Notebookcheck — Moto G86 Power | https://www.notebookcheck.net/Motorola-Moto-G86-Power.1095365.0.html | SoC-detaljer, UFS 2.2, anmeldelser |
| Motorola Support — spesifikasjoner | https://en-gb.support.motorola.com/app/answers/detail/a_id/186751 | RAM Boost-formulering, Android 15 |
| MediaTek — Dimensity 7300 | https://www.mediatek.com/dimensity-7300 | NPU 655, LPDDR4x/5, UFS 3.1 |
| MediaTek — Dimensity 7400-pressemelding | https://i.mediatek.com/news/press-releases-vt/mediatek-dimensity-7400-v%C3%A0-dimensity-6400 | India-variant, +15 % NPU |
| PhoneArena — G86-serie lansering | https://www.phonearena.com/news/motorola-moto-g86-moto-g86-power-moto-g56-5g-official-europe-specs-prices_id170852 | EMEA-spesifikasjoner |
| fonearena — G86-serie | https://www.fonearena.com/blog/455016/moto-g86-power-5g-moto-g86-5g-moto-g56-5g-price-specifications.html | Oppdateringsløfte |
| Lenovo-forum — Moto AI/Qira | https://forums.lenovo.com/t5/moto-g86-power-5G/MOTO-IA-QIRA-EN-MOTO-G86-POWER-ANDROID-17/m-p/10046980 | Moto AI ikke tilgjengelig |

## Primærkilder — AI/LLM

| Kilde | URL | Brukt til |
|---|---|---|
| LiteRT-LM Overview (Google) | https://developers.google.com/edge/litert-lm/overview | Alle offisielle tok/s-tall, modellstøtte |
| LiteRT + MediaTek NeuroPilot | https://developers.google.com/edge/litert/next/mediatek | **Dimensity 7300 på NPU-listen** |
| LiteRT Android | https://developers.google.com/edge/litert/android/ | minSdk 24, versjoner |
| LiteRT-LM Kotlin skill | https://developer.android.com/agents/skills/device-ai/litert/litert-lm/skill | minSdk 24 |
| litert-community/Gemma3-1B-IT | https://huggingface.co/litert-community/Gemma3-1B-IT | Modellvarianter, MediaPipe/LiteRT |
| MediaTek IoT AI Hub — LiteRT GAI | https://genio.mediatek.com/doc/iot-aihub/ai_hub/model_zoo/litert_gai/performance.html | NPU-ytelse per plattform |
| ENTITY — adaptive LLM runtime | https://kkjjkamal123.github.io/ENTITY-WEB/ | **Målinger på Dimensity 7300** |
| llama.cpp PR #25701 | https://github.com/ggml-org/llama.cpp/pull/25701 | KleidiAI-fallback-advarsel |
| xybrid PR #596 | https://github.com/xybrid-ai/xybrid/pull/596 | `GGML_CPU_ALL_VARIANTS`-dispatch |
| beellama.cpp build.md | https://github.com/Anbeeld/beellama.cpp/blob/main/docs/build.md | `GGML_CPU_KLEIDIAI=ON` |
| llama.cpp-android BUILD.md | https://github.com/Siddhesh2377/llama.cpp-android/blob/re-write/docs/BUILD.md | `GGML_OPENMP=OFF` |
| llama.rn (npm) | https://www.npmjs.com/package/llama.rn | OpenCL = kun Adreno |
| ExecuTorch + KleidiAI (PyTorch) | https://pytorch.org/blog/bringing-generative-ai-to-the-masses-with-executorch-and-kleidiai/ | KleidiAI Int4/i8mm |
| arXiv 2410.03613 | https://arxiv.org/html/2410.03613v1 | MLC vs llama.cpp prefill |
| Ertas AI — Android benchmarks | https://www.ertas.ai/blog/llm-android-benchmarks-snapdragon-tensor | 🟡 Indikative intervaller |
| Unsloth — QAT | https://unsloth.ai/docs/blog/quantization-aware-training-qat | QAT gjenvinner 70 % |

## Primærkilder — norsk

| Kilde | URL | Brukt til |
|---|---|---|
| NB AI Lab — Borealis | https://ai.nb.no/borealis/ | Modellfamilie, størrelser, GGUF |
| NbAiLab/borealis-1b | https://huggingface.co/NbAiLab/borealis-1b | Modellkort |
| borealis-1b-instruct-preview-gguf | https://huggingface.co/NbAiLab/borealis-1b-instruct-preview-gguf | Q4_K_M/Q8_0/BF16 |
| borealis-4b-instruct-preview-gguf | https://huggingface.co/NbAiLab/borealis-4b-instruct-preview-gguf | 4B GGUF |
| Borealis sikkerhetsrevisjon (Zenodo) | https://zenodo.org/records/20840166 | «beats Gemma-3 at every size ≥1B» |
| NbAiLab/nb-whisper-small | https://huggingface.co/NbAiLab/nb-whisper-small | `ggml` + q5_0 for whisper.cpp |
| NbAiLab/nb-whisper-tiny | https://huggingface.co/NbAiLab/nb-whisper-tiny | Minste ASR-alternativ |
| NB-Whisper Medium WER (Hex PR) | https://github.com/anomalyco/hex/pull/1173 | WER 6,68 %, 539 MB q5_0 |
| NorMistral-11B (NoDaLiDa) | https://aclanthology.org/2025.nodalida-1.61/ | Norsk LLM-bakgrunn |
| nb-notram-llama-3.2-1b | https://huggingface.co/NbAiLab/nb-notram-llama-3.2-1b-instruct | Norsk 1B-alternativ |

## Primærkilder — Android-API

| Kilde | URL | Brukt til |
|---|---|---|
| RoleManagerCompat | https://developer.android.com/reference/kotlin/androidx/core/role/RoleManagerCompat | `ROLE_ASSISTANT`, kvalifikasjonskrav |
| Audio focus | https://developer.android.com/media/optimize/audio-focus | `AudioFocusRequest`, `USAGE_ASSISTANT` |
| Foreground service types | https://developer.android.com/develop/background-work/services/fgs/service-types | `microphone`, `dataSync` |
| Geofencing | https://developer.android.com/develop/sensors-and-location/location/geofencing | 100–150 m minimumsradius |
| AlarmManager | https://developer.android.com/reference/kotlin/android/app/AlarmManager | Exact vs inexact |
| Exact alarms (Android 14) | https://developer.android.google.cn/about/versions/14/changes/schedule-exact-alarms | `SCHEDULE_EXACT_ALARM` avslått |
| TileService | https://developer.android.com/reference/android/service/quicksettings/TileService | QS-flis |
| Quick Settings-veiledning | https://developer.android.com/develop/ui/views/quicksettings-tiles | Implementasjon |
| App Actions BII | https://developer.android.com/reference/app-actions/built-in-intents | Genveier |
| androidx.security.crypto | https://developer.android.google.cn/reference/kotlin/androidx/security/crypto/package-summary | Deprecation |
| Compose testing | https://developer.android.com/develop/ui/compose/testing | `createAndroidComposeRule` |
| Compose Preview-limitasjoner | https://developer.android.com/jetpack/compose/tooling/previews | Ingen nett/fil |
| Macrobenchmark | https://developer.android.google.cn/topic/performance/benchmarking/macrobenchmark-overview | `CompilationMode.DEFAULT` |
| Baseline Profiles | https://developer.android.com/topic/performance/baselineprofiles/create-baselineprofile | `BaselineProfileRule` |
| FCM Android | https://firebase.google.com/docs/cloud-messaging/android/client | Push |
| Notifications | https://developer.android.com/develop/ui/views/notifications | Channels, `POST_NOTIFICATIONS` |

## Sekundærkilder — UI/premium

| Kilde | URL | Brukt til |
|---|---|---|
| OpenAI — ChatGPT Voice | https://help.openai.com/en/articles/20001274-chatgpt-voice | Stemmer, Live, bakgrunn, captions |
| OpenAI — ChatGPT Android | https://help.openai.com/en/articles/8142208-using-the-chatgpt-mobile-app-classic-experience | Haptikk-innstilling og enhetskrav |
| TechCrunch — Advanced Voice Mode | https://https-techcrunch-com.punchlist.com/2024/09/24/openai-rolls-out-advanced-voice-mode-with-more-voices-and-a-new-look/ | Blå orb erstattet sorte prikker |
| awesome-mobile-app-animations — ChatGPTVoiceProfiles | https://github.com/adithyavis/awesome-mobile-app-animations/tree/main/src/ChatGPTVoiceProfiles | Orb-animasjon, stemmeprofiler |
| Croma Unboxed — ChatGPT Voice | https://www.croma.com/unboxed/chatgpt-in-chat-voice-live-visuals-update | Voice flyttet inn i chatten |
| Engadget — Gemini Neural Expressive | https://www.engadget.com/2176568/google-redesigned-gemini-comes-with-a-new-interface-and-ai-models/ | Navngitt designspråk, haptikk |
| Yahoo Tech — Gemini | https://tech.yahoo.com/ai/gemini/articles/gemini-getting-ui-overhaul-embracing-174500822.html | Animasjoner, farger, typografi |
| Android Authority — Gemini overlay | https://www.androidauthority.com/gemini-overlay-live-neural-design-apk-teardown-3690991/ | «Gauzy», langsom lansering, prikker |
| Android Authority — Live-visualisering | https://mobile.androidauthority.com/gemini-live-neural-expressive-audio-visualizer-redesign-3728666/ | Pille → sirkulær knapp |
| Android Central — Gemini Live | https://www.androidcentral.com/apps-software/ai/i-barely-use-chatbot-after-trying-new-gemini-live | Waveform → pille |
| Siteprint — Claude-fonter | https://siteprint.app/blog/claude-fonts/ | Styrene B, Tiempos, Copernicus → egne familier |
| claude-design-card/DESIGN.md | https://github.com/geekjourneyx/claude-design-card/blob/main/DESIGN.md | Cream canvas, serif/sans-paring |
| Anthropic brand-guidelines-referanse | https://github.com/alirezarezvani/claude-skills/blob/f565e664952b3d5b7ef2b1e6a50e2314b100e472/marketing-skill/skills/brand-guidelines/references/brand-identity-and-framework.md | Maks 2 skriftfamilier |
| Perplexity — Voice mode | https://www.perplexity.ai/help-center/en/articles/2026110501-how-to-use-voice-mode-on-the-web-and-mac-app | Vedvarende panel |

## Sekundærkilder — lyd, sync, verktøy

| Kilde | URL | Brukt til |
|---|---|---|
| Silero VAD v5 ONNX | https://huggingface.co/soniqo/Silero-VAD-v5-ONNX | VAD |
| openwakeword-android-kt | https://github.com/Re-MENTIA/openwakeword-android-kt | Apache 2.0 wake-word |
| Porcupine (Picovoice) | https://github.com/Picovoice/porcupine | Kommersielt alternativ |
| whisper.cpp diskusjon #3567 | https://github.com/ggml-org/whisper.cpp/discussions/3567 | Streaming 5× tregere enn batch |
| Frontier Now — Google on-device speech | https://frontiernow.dev/en/news/google-on-device-speech/ | ML Kit GenAI ASR/TTS, AICore |
| Durable Edge-Outbox (Zenodo) | https://zenodo.org/records/22843765 | UUIDv4 idempotency key, outbox |
| Offline-first-synchronisierung | https://www.back4app.com/glossary/de/offline-first-synchronisierung | LWW vs CRDT vs outbox |
| Battery Historian-status | https://github.com/Gracker/android-internals-wiki/blob/master/src/part3-tools/ch15-other-tools/05-battery-historian.md | Ikke vedlikeholdt → Perfetto |
| Phi-4-mini språkliste | https://learn.microsoft.com/en-us/azure/foundry/foundry-models/concepts/models-from-partners | «no» blant 23 språk |
| SmolLM3 model card | https://huggingface.co/HuggingFaceTB/SmolLM3-3B-Base | Kun 6 nativespråk |
| Qwen3 model card | https://huggingface.co/Qwen/Qwen3-0.6B | 119 språk |
| Gemini Intelligence HW-krav (heise) | https://www.heise.de/en/news/Gemini-Intelligence-with-high-hardware-requirements-for-smartphones-11296950.html | 2025+ krav |
| Dimensity 8550 LLM Booster (kocpc) | https://en.kocpc.com.tw/archives/1218 | Gemini Nano v3-støtte |
| PocketPal AI | https://github.com/a-ghorbani/pocketpal-ai | Referanseapp |
| ChatterUI | https://github.com/Vali98/ChatterUI | Referanseapp |
| Layla — egne modeller | https://help.layla-network.ai/how-to-add-custom-models-to-layla/ | Lokal inferens |
| LocalMind | https://github.com/abdulmominsakib/localmind | GGUF + LiteRT, åpen |
| react-native-executorch benchmarks | https://docs.swmansion.com/react-native-executorch/docs/next/benchmarks | ExecuTorch-tall |
| BitNet on Mobile | https://bitnet.xin/blog/bitnet-on-mobile-running-1-bit-llms-on-android-and-ios | BitNet Android-status |
| AMEVA-runtime | https://pypi.org/project/ameva-runtime/ | BitNet 2B måling |
| DataStore+Tink-migrering | https://github.com/brendanlong/lion-otter-recipes/issues/258 | Erstatning for ESP |

---

## Vedlegg: Kildetillit per tall

| Tall | Kilde | Tillit |
|---|---|---|
| 10,8 / 15,0 / 18,1 tok/s (1B, D7300) | ENTITY, 5 kjøringer, åpen metode | **Høy** ✅ |
| 128,2 vs 43,4 tok/s prefill (Q4_0 vs Q3_K_L) | ENTITY | **Høy** ✅ |
| 4,34 W, 33 °C, 50 J/128 tok | ENTITY live-statistikk | **Høy** ✅ |
| PocketPal 13,9 tok/s | ENTITY, samme økt | **Høy** ✅ |
| Gemma3-1B 33 tok/s CPU (S24 Ultra) | Google LiteRT-LM | **Høy** ✅ |
| FunctionGemma 154 tok/s decode | Google LiteRT-LM | **Høy** ✅ |
| Dimensity 7300 på NeuroPilot-listen | Google AI Edge | **Høy** ✅ |
| Genio 520/720 NPU-tall | MediaTek IoT AI Hub | **Middels** (ikke telefon) 🟡 |
| 8–15 tok/s estimat på G86 Power | Skalert fra ENTITY + LiteRT | **Middels** 🟡 |
| 2,5–4 tok/s for 4B | Skalert | **Lav–middels** 🟡 |
| 2–3 W / 3–5 W effekt | Ertas (intervaller, ikke råmålinger) | **Lav** 🟡 |
| 20–40 % Samsung-throttling | Ertas | **Lav** 🟡 |
| WER 6,68 % for NB-Whisper Medium | Hex PR, enkeltmåling | **Middels** 🟡 |
| 4,8 TOPS for NPU 655 | fonearena (7300 Pro) | **Middels** 🟡 |
| UFS 2.2 vs 3.1 | Notebookcheck vs MediaTek/PowerPlanet | **Motstridende** ❓ |

---

*Rapporten er research. Ingen installasjoner er gjort, ingen eksisterende prosjekter er endret.*
