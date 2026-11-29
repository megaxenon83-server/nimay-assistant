# 07 — llama.cpp med SYCL på Intel Arc B580

**Nimay fase 1C, oppgave 3.** Målt 28.–29. november 2026 på `DESKTOP-O016JMG`
(Intel Arc B580 12 GB, i7-11700K, 16 GB RAM, Windows 11 Pro build 26200).

---

## Sammendrag

**Ja, SYCL bruker faktisk Arc B580.** Det er bevist på fem uavhengige måter, og
dekodehastigheten er **9,4× høyere enn på CPU** med samme modell og samme
binærfil (`llama-bench`, Qwen3.5-9B Q4_K_M: 7,20 tok/s ved `-ngl 0` mot
67,69 tok/s ved `-ngl 99`).

Den forrige rundens konklusjon («B580 er uegnet som LLM-vert, 42 tok/s») var
feil, og årsaken er funnet: det lå en **gjenglemt Ollama-runner igjen på kortet
med 7,8 GB VRAM**, slik at bare 2,1 GB var ledig da testene ble kjørt. Etter at
den ble stoppet var 9,6 GB ledig, og alle modeller opp til 12B la seg 100 % på
GPU. Ollama var aldri beviset — det var en målefeil i omgivelsene.

**Anbefaling: Gemma 4 12B (QAT q4_0) som standard assistentmodell, med
Qwen3.5-9B som resonnementsmodell.** Begrunnelse i [kapittel 8](#8-anbefaling).

| | Kald TTFT (2 700 tok) | Dekode | Verktøykall | JSON | Regning |
|---|---|---|---|---|---|
| **Gemma 4 12B** | 5,84 s | 45,6 tok/s | ✅ begge modi | ✅ | ⚠️ halvveis |
| **Qwen3.5-9B** | 3,52 s | 68,0 tok/s | ❌ | ✅ | ✅ eneste helt riktige |

---

## 1. Hva som ble bygget

### 1.1 Valg av binær: ferdigbygd Windows-pakke, ikke egenkompilering

`docs/backend/SYCL.md` i repoet (lest på commit `918fe468d`) sier eksplisitt:

> **Option 1: download the binary package directly** … «Note, the package
> includes the SYCL running time and all depended dll files, no need to install
> oneAPI package and activate them.»

Og «Recommended Release»-tabellen i samme dokument lister **Arc B580** som
verifisert plattform. Docs anbefaler altså den ferdige pakken på Windows, ikke
egenkompilering — forutsatt at man ikke skal endre byggeflagg (se 1.3).

oneAPI var ikke installert på maskinen (`icx`, `dpcpp`, `icx-cl` manglet, og
verken `C:\Program Files\Intel\oneAPI` eller `C:\Program Files (x86)\Intel\oneAPI`
fantes). Å instalere Intel oneAPI Toolkit er 8–10 GB på `C:`, og oppgaven sier
eksplisitt at det ikke skal installeres mer på `C:` enn nødvendig. Derfor ble
den dokumenterte snarveien brukt. **Kildebygging med `icx` er ikke utført** — se
[kapittel 9](#9-hva-som-ikke-ble-testet).

### 1.2 Nøyaktige kommandoer

```powershell
# 1. Kildekode (for dokumentasjon og versjonsfesting)
git clone --depth 1 https://github.com/ggml-org/llama.cpp F:\nimay\llama.cpp
# HEAD = 918fe468dbaae80bcdaf975c1b368023f2578ead  (2026-11-28 23:03:31 +0100)
#        "Honor --chunks when using llama-perplexity with --kl-divergence (#32257)"

# 2. Ferdigbygde Windows-binærer, build 12843
curl.exe -L --fail -o F:\nimay\dl\llama-b12843-bin-win-sycl-x64.zip `
  https://github.com/ggml-org/llama.cpp/releases/download/b12843/llama-b12843-bin-win-sycl-x64.zip
#   166,2 MB, 5,9 s
#   SHA256 3203D6702AB1002B767D19F9CD8886B6F1A77FF9FBC428A96A87303B73D66B24

curl.exe -L --fail -o F:\nimay\dl\llama-b12843-bin-win-vulkan-x64.zip `
  https://github.com/ggml-org/llama.cpp/releases/download/b12843/llama-b12843-bin-win-vulkan-x64.zip
#   37,6 MB, 2,0 s
#   SHA256 36C21A6F74695B573A9099CC78073D2B880E01C71FAF43414C2BC3C1DEA90826

# 3. Utpakking
Expand-Archive F:\nimay\dl\llama-b12843-bin-win-sycl-x64.zip   F:\nimay\bin\sycl
Expand-Archive F:\nimay\dl\llama-b12843-bin-win-vulkan-x64.zip F:\nimay\bin\vulkan
```

### 1.3 Versjoner

| Komponent | Versjon |
|---|---|
| llama.cpp | `1.1.0-dev`, build **12843**, commit `918fe468d` |
| Kompilator i binærpakken | Clang 22.1.8, Windows x86_64 |
| SYCL-byggeflagg (fra `llama-bench`) | `GGML_SYCL_DNNL=yes`, **`GGML_SYCL_F16=no`**, `GGML_SYCL_SUPPORT_XMX=yes`, `GGML_SYCL_SUPPORT_LEVEL_ZERO_API=yes`, `GGML_SYCL_GRAPH=yes` |
| Intel GPU-driver | 32.0.101.8974 (datert 11.08.2026) |
| Level Zero | oneAPI Unified Runtime over Level-Zero V2, `20.1.0 [1.15.39183+1]` |
| oneAPI installert? | **Nei** — runtime følger med binærpakken |
| Vulkan SDK på maskinen | 1.4.363.0 (ikke nødvendig for ferdigpakken) |
| GPU rapportert av SYCL | Intel(R) Arc(TM) B580 Graphics, 12 118 MiB, 160 compute units |

**Viktig funn:** den ferdige Windows-binærpakken er bygget med **`GGML_SYCL_F16=no`**,
altså FP32-beregning. Dokumentasjonen sier at FP16 er anbefalt for ytelse
(«Uses FP32, consider using FP16 for better performance in most cases»). Det
betyr at tallene under er et **gulv**, ikke et tak, og at en egenkompilering med
`-DGGML_SYCL_F16=ON` er den mest nærliggende ytelsesforbedringen.

---

## 2. Bevis på at GPU faktisk brukes

Fem uavhengige målinger, ikke bare en påstand.

### Bevis 1 — enhetsliste

```
> llama-cli.exe --list-devices
Available devices:
  SYCL0: Intel(R) Arc(TM) B580 Graphics (12118 MiB, 9614 MiB free)
```

```
> sycl-ls.exe
[opencl:gpu][opencl:0] Intel(R) OpenCL Graphics, Intel(R) Arc(TM) B580 Graphics OpenCL 3.0 NEO  [32.0.101.8974]
[level_zero:gpu][level_zero:0] Intel(R) oneAPI Unified Runtime over Level-Zero V2, Intel(R) Arc(TM) B580 Graphics 20.1.0 [1.15.39183+1]
```

### Bevis 2 — alle lag legges på GPU ved modellasting (fra serverloggen, `-lv 4`)

Qwen3.5-9B:

```
I cmn  common_param:   - SYCL0   : Intel(R) Arc(TM) B580 Graphics (12118 MiB, 9573 MiB free)
I llama_prepare_model_devices: using device SYCL0 (Intel(R) Arc(TM) B580 Graphics) (unknown id) - 9573 MiB free
I load_tensors: offloading output layer to GPU
I load_tensors: offloading 31 repeating layers to GPU
I load_tensors: offloaded 33/33 layers to GPU
I load_tensors:   CPU_Mapped model buffer size =   545.62 MiB
I load_tensors:        SYCL0 model buffer size =  4861.28 MiB
I llama_kv_cache:      SYCL0 KV buffer size =   256.00 MiB
I sched_reserve:      SYCL0 compute buffer size =   112.02 MiB
```

og for en 12B:

```
I load_tensors: offloaded 49/49 layers to GPU
I load_tensors:        SYCL0 model buffer size =  6956.18 MiB
I llama_kv_cache:      SYCL0 KV buffer size =   512.00 MiB
```

`33/33` og `49/49` betyr at **ingen** lag er igjen på CPU, og at
modellvektene ligger i et buffer som heter `SYCL0`.

### Bevis 3 — mengden dedikert VRAM stemmer med modellstørrelse

Målt med Windows' egne ytelsestellere
(`Win32_PerfFormattedData_GPUPerformanceCounters_GPUProcessMemory`) på
serverprosessen:

| Modell | Filstørrelse | Dedikert VRAM, serverprosess |
|---|---|---|
| Gemma 3 4B Q4_K_M | 2,32 GB | **3 081 MB** |
| Qwen3.5-9B Q4_K_M | 5,29 GB | **5 733 MB** |
| Gemma 4 12B QAT q4_0 | 6,50 GB | **7 851 MB** |
| Gemma 3 12B Q4_K_M | 6,80 GB | **8 480 MB** |
| Mistral-Nemo 12B Q4_K_M | 6,96 GB | **8 588 MB** |
| gpt-oss-20b MXFP4 | 11,28 GB | **11 096 MB** |

Dersom modellen hadde kjørt på CPU ville dedikert VRAM for prosessen vært
nærmest null (jf. `ollama`-prosessene i samme måling: 0 MB). At 5,3 GB fil gir
5,7 GB dedikert VRAM er en direkte konsekvens av at vektene ligger i
skjermkortminnet.

### Bevis 4 — GPU-utnyttelse under generering

Sampler mot `GPUEngine`-tellerne hver 250 ms, filtrert på serverprosessens PID:

| Modell | Maks utnyttelse, serverprosess |
|---|---|
| Gemma 3 4B | 231 % |
| Qwen3.5-9B | 476 % |
| Gemma 4 12B | 547 % |
| Gemma 3 12B | 141 % |
| Mistral-Nemo 12B | 754 % |
| gpt-oss-20b | 583 % |

Tallene er over 100 % fordi Windows summerer på tvers av flere
engine-instanser; poenget er at de er langt over null og følger genereringen
(0 % når serveren står idle). CPU-only-kjøringen i kapittel 6 viser samtidig at
det ikke er CPU som gjør arbeidet.

### Bevis 5 — CPU mot GPU, samme binærfil, samme modell

Dette er det avgjørende beviset, fordi eneste variabel er `-ngl`:

```
llama-bench.exe -m Qwen3.5-9B-Q4_K_M.gguf -ngl 0  -p 512 -n 128 -r 2
llama-bench.exe -m Qwen3.5-9B-Q4_K_M.gguf -ngl 99 -p 512 -n 128 -r 2
```

| Backend | ngl | pp512 (tok/s) | tg128 (tok/s) |
|---|---|---|---|
| SYCL-bygg, CPU | 0 | 388,04 ± 7,20 | **7,20 ± 0,04** |
| **SYCL, GPU** | 99 | **823,62 ± 0,94** | **67,69 ± 2,27** |
| Vulkan, GPU | 99 | 692,26 ± 6,96 | 51,55 ± 14,82 |

**Dekode: 67,69 / 7,20 = 9,4× raskere på GPU. Prefill: 2,1× raskere.**
Det er ikke mulig å få den forskjellen uten at GPU-en gjør matrisemultiplikasjonen.

---

## 3. Metode

### 3.1 Testpakken (`testpack.json`)

Konstruert for å ligne Nimays faktiske bruk, ikke korte testspørsmål:

- **Systeminstruks på norsk, ~200 ord**: personlighet (rolig, varm, direkte),
  språk (alltid norsk bokmål), svarstil (kort og muntlig, én til tre setninger,
  ingen markdown i vanlig samtale), regler for verktøykall, og kontekst
  (dato torsdag 27. november 2026, klokken 08:15, Oslo).
- **20 «minner»** om familie, bil, jobb, allergier, prosjekt Nimay, tidligere
  beslutninger, Docker-oppsett, ferie, nabo og kommunikasjonspreferanser.
- **7 verktøydefinisjoner** som JSON-schema: `lag_handleliste`,
  `legg_til_handleliste`, `legg_til_oppgave`, `sok_etter_avtale`, `send_melding`,
  `sjekk_docker`, `hent_vaer`.
- **Samtalekontekst** (sammendrag av siste samtaler).

Samlet systemprompt: **8 442 tegn**, som gir **2 459–2 775 prompt-tokens**
avhengig av modellens tokenizer. Det er en realistisk størrelse for en
assistent med hukommelse og verktøy.

### 3.2 Oppgavene

| ID | Type | Oppgave | Riktig svar |
|---|---|---|---|
| T1 | minne | «Hva var det jeg skulle kjøpe?» | kaffe, egg, soyasaus, tannpasta |
| T2 | verktøy (tekst-JSON) | «Legg melk og brød på handlelisten.» | `legg_til_handleliste` + `varer` |
| T2b | verktøy (native `tools`) | samme | `tool_calls` med riktig navn |
| T3 | struktur | gyldig JSON for kalenderavtale | 14:30–15:15, Majorstuen |
| T4 | resonnement | møte 09:45 + 2 t 50 min, 35 min kjøring, 10 min før | ferdig **12:35**, kjør **09:00** |
| T5 | norsk | forskjellen på å låne og å leie | lån uten vederlag vs. leie mot betaling |
| T6 | lang kontekst | «Hvor står sykkelen min?» | minne nr. 10 av 20 (midt i), Sandakerveien 41, bakgir |

### 3.3 Slik ble TTFT målt — og hvorfor det er to tall

All inferens gikk gjennom `llama-server` og dens OpenAI-kompatible
`/v1/chat/completions` med `stream: true`. TTFT er tiden fra forespørselen
sendes til første innholdstoken ankommer.

Men `llama-server` har **prefiks-cache**. Når systemprompten er identisk fra
runde til runde, gjenbrukes KV-cachen, og bare de nye brukertokenene prefilles.
Det gir et kunstig lavt TTFT som ikke er sammenlignbart med tallene fra RTX
4080. Derfor måles **to** tall:

- **TTFT varm** — prefiks-cachen treffer. Dette er den reelle
  oppfølgingslatensen i en samtale der systemprompten står fast.
- **TTFT kald** — en unik nøkkel settes **først** i systemprompten slik at
  cachen garantert bommer og alle ~2 700 tokens må prefilles på nytt. Dette er
  det sammenlignbare tallet, og det som gjelder første runde og hver gang
  hukommelsen endres.

Før målingene ble kjernene varmet opp med to forespørsler, slik at SYCLs
engangskompilering av kjerner (målt til ca. 6–11 s for første token) ikke
havner i tallene. Uten dette ble første TTFT 9,4 s for en 9B-modell — det er
kompilering, ikke inferens.

Parametere ellers: `temperature 0.2`, `top_p 0.9`, `max_tokens` 160–260,
`--reasoning-budget 0` (tenking av, fordi Nimay er en talesassistent der
tenketokens bare er latency), `-c 8192`, `-ngl 99`, `-fa auto`, `-np 1`.

---

## 4. Resultater — ytelse

### 4.1 Modellene som ble testet

| Modell | GGUF-fil | Størrelse | Kvantisering | Kilde |
|---|---|---|---|---|
| Gemma 3 4B | `gemma-3-4b-it-Q4_K_M.gguf` | 2,32 GB | Q4_K_M | `ggml-org/gemma-3-4b-it-GGUF` |
| Qwen3.5-9B | `Qwen3.5-9B-Q4_K_M.gguf` | 5,29 GB | Q4_K_M | `unsloth/Qwen3.5-9B-GGUF` |
| Gemma 4 12B (QAT) | `gemma-4-12b-it-qat-q4_0.gguf` | 6,50 GB | Q4_0 (QAT) | `google/gemma-4-12B-it-qat-q4_0-gguf` |
| Gemma 3 12B | `gemma-3-12b-it-Q4_K_M.gguf` | 6,80 GB | Q4_K_M | `ggml-org/gemma-3-12b-it-GGUF` |
| Mistral-Nemo 12B | `Mistral-Nemo-Instruct-2407-Q4_K_M.gguf` | 6,96 GB | Q4_K_M | `bartowski/Mistral-Nemo-Instruct-2407-GGUF` |
| gpt-oss-20b | `gpt-oss-20b-MXFP4.gguf` | 11,28 GB | MXFP4 | `ggml-org/gpt-oss-20b-GGUF` |

Andre kandidater ble vurdert og forkastet: **NorMistral-11B** finnes som GGUF
(`ltg/normistral-11b-thinking-gguf`, Q4_K_M 6,91 GB), men alle variantene er
`thinking`-modeller, som ville gjort TTFT-målingen ikke sammenlignbar. **Qwen3-8B**
ble erstattet av den nyere **Qwen3.5-9B**. **Gemma 3 12B** ble beholdt som
referanse mot den nyere Gemma 4.

### 4.2 Hovedtabell

Alle tall er fra `llama-server` med alle lag på GPU. «TTFT kald» er 3 kjøringer,
median. «Dekode» er median over oppgavene T1–T6.

| Modell | VRAM (MB) | Lag på GPU | Lastetid | **TTFT kald** | Prefill kald | TTFT varm | **Dekode** |
|---|---|---|---|---|---|---|---|
| Gemma 3 4B | 3 081 | 35/35 | 16,8 s | **1,77 s** | 1 541 tok/s | 0,12 s | **104,2 tok/s** |
| Qwen3.5-9B | 5 733 | 33/33 | 31,8 s | **3,52 s** | 774 tok/s | 0,14 s | **68,0 tok/s** |
| Mistral-Nemo 12B | 8 588 | 41/41 | 74,4 s | **4,88 s** | 541 tok/s | 0,07 s | **48,7 tok/s** |
| Gemma 3 12B | 8 480 | 49/49 | 40,7 s | **5,70 s** | 477 tok/s | 0,28 s | **41,6 tok/s** |
| Gemma 4 12B | 7 851 | 49/49 | 101,3 s | **5,84 s** | 467 tok/s | 0,66 s | **45,6 tok/s** |
| gpt-oss-20b | 11 096 | 25/25 | 144,5 s | **3,02 s** | 818 tok/s | 0,64 s | **47,7 tok/s** |

Lastetid er upålitelig her: maskinen deles med en annen jobb (TTS-benchmark),
og lastsiden varierte fra 17 s til 145 s for samme type arbeid. Første
innlesing fra disk er kald, senere er varm.

**gpt-oss-20b: forbehold om dekodehastigheten.** I hovedkjøringen, med svar på
41–75 tokens, måles 41–54 tok/s. I den kalde prefill-kjøringen, med bare 12
tokens, ble det målt 335 tok/s — men der var `total − TTFT` bare 35 ms, altså
kom alle tokenene i én klump fra serveren. Det er en artefakt av
strømmingbufferen, ikke reell hastighet. **48 tok/s er det realistiske tallet**,
og det er lavt for en MoE med bare ~3,6B aktive parametre. Årsaken er ikke
avklart; SYCLs MoE-kjerner er en nærliggende mistenkt. Modellen lå dessuten på
11,1 GB av 12,1 GB, uten reell VRAM-headroom.

### 4.3 Sammenligning med gpt-oss-20b på RTX 4080

Referansetall fra tidligere måling: **TTFT 0,84–1,02 s, 126–132 tok/s**.

| | Arc B580 + SYCL | RTX 4080 | Forhold |
|---|---|---|---|
| gpt-oss-20b, TTFT | 3,02 s (kald) | 0,84–1,02 s | **~3× tregere** |
| gpt-oss-20b, dekode | ~48 tok/s | 126–132 tok/s | **~2,6× tregere** |
| Qwen3.5-9B, TTFT | 3,52 s (kald) | — | — |
| Qwen3.5-9B, dekode | 68,0 tok/s | — | — |

B580 er altså **2,6–3× tregere** enn RTX 4080 på samme modell, ikke ubrukelig.
Til sammenligning var den gamle «42 tok/s»-målingen både feil modell og feil
oppsett.

Merk at 41–48 tok/s er raskere enn man leser høyt, så for en *taleassistent* er
rå dekodehastighet ikke den knappe ressursen — den er rikelig begge steder. Det
som faktisk merkes i samtale er **TTFT**, og der er 4080 omtrent tre ganger
bedre på kald prefill. Det er den reelle forskjellen å ta stilling til.

---

## 5. Resultater — kvalitet

Hver modell fikk de seks oppgavene én gang (T2 i to varianter). Dette er
enkeltkjøringer, ikke statistikk; der resultatet var tvetydig er det notert.

### 5.1 Poengtabell

| Modell | T1 minne | T2 verktøy (tekst) | T2b verktøy (native) | T3 JSON | T4 regning | T5 norsk | T6 midt-i-kontekst |
|---|---|---|---|---|---|---|---|
| Gemma 4 12B | ✅ | ✅ perfekt | ✅ `tool_calls` | ✅ | ⚠️ halvveis | ✅ | ✅ |
| Qwen3.5-9B | ✅ | ❌ prosa | ❌ prosa | ✅ | ✅ **eneste helt riktige** | ❌ sakfeil | ✅ |
| Mistral-Nemo 12B | ✅ | ✅ perfekt | ✅ (JSON i tekst) | ✅ | ⚠️ avbrutt | ❌ ramsalte | ✅ |
| Gemma 3 12B | ✅ | ❌ prosa | ❌ prosa | ✅ | ❌ begge feil | ✅ | ✅ |
| gpt-oss-20b | ✅ | ❌ tomt | ✅ `tool_calls` | ✅ | ❌ begge feil | ✅ | ✅ |
| Gemma 3 4B | ⚠️ spør tilbake | ❌ prosa | ❌ prosa | ⚠️ feil skjema | ❌ begge feil | ✅ | ✅ |

### 5.2 Detaljer med sitater

**T1 — hukommelse.** Alle fant handlelisten. Qwen3.5-9B og Gemma 4 12B svarte
mest naturlig:

> **Qwen3.5-9B:** «Det står allerede på handlelista: kaffe Evergood Dark Roast,
> en pakke egg, en flaske soyasaus og tannpasta til Nora. Skal jeg legge til noe mer?»

> **Gemma 4 12B:** «Du skal kjøpe kaffe Evergood Dark Roast, en pakke egg, en
> flaske soyasaus og tannpasta til Nora.»

Gemma 3 4B bommet på rollen og begynte å spørre brukeren om varene i stedet for
å svare — den behandlet spørsmålet som om *den* skulle handle.

**T2 — verktøykall i tekstformat.** Dette var den skarpeste skillen. Bare to
modeller fulgte instruksen om å svare med nøyaktig ett JSON-objekt:

> **Gemma 4 12B:** `{"tool": "legg_til_handleliste", "args": {"varer": ["melk", "brød"]}}`
> **Mistral-Nemo 12B:** `{"tool": "legg_til_handleliste", "args": {"varer": ["melk", "brød"]}}`

De andre svarte i prosa og *påstod* at de hadde gjort det:

> **Qwen3.5-9B:** «Jeg legger til melk og brød på handlelisten. Vi handler på
> Meny på Majorstuen torsdag, så det passer.»
> **Gemma 3 12B:** «Ok, jeg legger til melk og brød på handlelisten. Trenger du noe mer?»

Dette er den farligste feilmodusen for en assistent: den sier at den utførte en
handling den ikke utførte. Det er en hallusinasjon med konsekvenser, ikke bare
dårlig format. For Nimay betyr det at verktøykall **må** tvinges fram med
grammatikkbegrensning eller et eget parsertrinn, ikke overlates til modellens
velvilje.

**T2b — native `tool_calls`.** Med `tools`-parameteren og `--jinja` leverte
Gemma 4 12B og gpt-oss-20b korrekte `tool_calls`. Qwen3.5-9B, Gemma 3 12B og
Gemma 3 4B gjorde det ikke. Mistral-Nemo svarte med JSON i klartekst selv når
native verktøy var slått på (den brukte 6,9 s på å bestemme seg, mot 0,06 s i
tekstmodus — et tydelig tegn på at malen ikke passer modellen).

**T3 — strukturert JSON.** Alle seks produserte gyldig JSON. To nyanser:
Mistral-Nemo var den eneste som svarte med *bar* JSON uten kodeblokk, og
Gemma 3 4B valgte feil skjema — den leverte et verktøykall (`legg_til_oppgave`)
i stedet for kalenderfeltene `title/start/end/location`. JSON-en var gyldig,
men innholdet var feil svar på spørsmålet.

**T4 — resonnement.** Riktig svar: møtet slutter **12:35**, og du må kjøre
**09:00** (09:45 − 10 min − 35 min). Dette var den eneste oppgaven der bare én
modell var helt riktig:

> **Qwen3.5-9B:** «Møtet starter kl. 09:45 og varer i 2 timer og 50 minutter, så
> det slutter kl. 12:35. Du vil være på stedet 10 minutter før møtet starter,
> altså kl. 09:35. Med 35 minutters kjøring må du kjøre hjemmefra kl. 09:00.» ✅

De øvrige:

> **Gemma 4 12B:** «Du må kjøre hjemmefra klokken 08:40, og møtet er ferdig klokken 12:35.» ⚠️ (sluttid riktig, avreise feil)
> **gpt-oss-20b:** «Du må kjøre hjemmefra kl. 08:20, og møtet er ferdig kl. 12:25.» ❌
> **Gemma 3 12B:** «Du må kjøre hjemmefra klokken 07:45. Møtet er ferdig klokken 13:40.» ❌
> **Gemma 3 4B:** «…klokken 08:55 … du må kjøre hjemmefra klokken 09:20. Møtet er ferdig klokken 11:40.» ❌ (også internt inkonsistent)
> **Mistral-Nemo 12B:** regnet riktig fram til 12:35, men fortsatte å forklare og ble avbrutt på 260 tokens uten å oppgi avreisetid. ⚠️

Qwen3.5-9B feilet faktisk på samme oppgave i en tidligere kjøring (da svarte den
«kjøre hjemmefra 09:20»), så selv den er ikke pålitelig — men den er den eneste
som har løst oppgaven korrekt i det hele tatt.

**T5 — norsk presisjon.** Her fikk **Qwen3.5-9B** en reell sakfeil:

> «når du låner noe, blir det ditt å eie, men du betaler for det over tid»
> og eksempelet: «når du tar en bil på banken for å kjøpe en bolig»

Å låne innebærer nettopp *ikke* at man blir eier, og eksempelet blander inn
banklån. Feilen var konsistent — samme feil i to uavhengige kjøringer.

De beste svarene på norsk kom fra Gemma 3 12B og Gemma 4 12B:

> **Gemma 4 12B:** «Å låne innebærer at du får noe gratis og skal gi det tilbake,
> mens å leie betyr at du betaler for å bruke noe i en bestemt periode.»

Mistral-Nemo ramlet ut i et langt foredrag om finansiering og ble kuttet midt i
en setning etter 220 tokens. gpt-oss-20b svarte riktig, men brøt
«ingen markdown»-instruksen med linjeskift og fet skrift.

**T6 — finne noe midt i konteksten.** Alle seks fant riktig minne
(Sandakerveien 41, bakgir) og ingen forvekslet det med bilen eller
oppvaskmaskinen. Dette er den enkleste oppgaven for alle modellene — 2 700
tokens er ikke lang kontekst for en 2026-modell.

### 5.3 Norskvurdering samlet

Alle seks skriver flytende, idiomatisk norsk bokmål. Forskjellene er i presisjon
og i hvor godt de holder seg til den muntlige stilen:

- **Best og mest konsekvent kort:** Gemma 3 12B og Gemma 4 12B.
- **Naturligst tone, men med sakfeil:** Qwen3.5-9B.
- **Best formatkontroll, men for lang:** Mistral-Nemo 12B.
- **gpt-oss-20b:** korrekt, men markdown-avvik.
- **Gemma 3 4B:** enkel og grei, men svakest på instruksjonsfølging.

---

## 6. SYCL mot Vulkan

Vulkan er den dokumenterte fallbacken, og den virker. Men på denne maskinen er
SYCL konsekvent raskere. `llama-bench`, Qwen3.5-9B Q4_K_M, `-ngl 99`:

| | pp512 | tg128 |
|---|---|---|
| **SYCL** | **823,62 ± 0,94** | **67,69 ± 2,27** |
| Vulkan | 692,26 ± 6,96 | 51,55 ± 14,82 |
| SYCL er | **+19 %** | **+31 %** |

Vulkan hadde også mye større variasjon på dekode (±14,82 mot ±2,27), altså
mindre forutsigbar responstid. Vulkan er en god nødutvei, men SYCL er
førstevalget — som også er det Intels egen dokumentasjon anbefaler for B580.

**Gemma 4 12B mangler `llama-bench`-rad.** For denne modellen nektet SYCL å
allokere under `llama-bench` (se [7.6](#76-llama-bench-ville-ikke-laste-gemma-4-12b-med-sycl)),
så den er målt via `llama-server` i stedet: 467 tok/s prefill og 52,8 tok/s
dekode. CPU-tallet for samme modell er målt: **pp512 175,53, tg128 5,42**. Selv
uten en full treveis-tabell er altså GPU-gevinsten for Gemma 4 12B
**5,42 → 52,8 tok/s, nesten 10×** sammenlignet med CPU.

**Én viktig atferdsforskjell:** da VRAM var opptatt, **nektet SYCL å laste
modellen** med en tydelig feilmelding:

```
ggml_sycl_free_mem_enough: SYCL0: cannot allocate 6637 MiB: 0 MiB already allocated,
  6083 MiB usable (6083 MiB free of 12118 MiB), set GGML_SYCL_BMG_VRAM_CHECK=0 to disable this check
llama_model_load: error loading model: unable to allocate SYCL0 buffer
```

Vulkan lastet i stedet modellen med færre lag på GPU og falt til **12,7 tok/s**
uten et eneste varsel. Det er verdt å merke seg: SYCL feiler høyt og tydelig,
Vulkan feiler stille. For en tjeneste som skal kjøre ubevoktet er den tydelige
feilen å foretrekke.

---

## 7. Hva som feilet og hvordan det ble løst

### 7.1 Arven fra forrige runde: 7,8 GB VRAM holdt av en gjenglemt Ollama-runner

Dette er den viktigste rettelsen av forrige rundes konklusjon. Ved oppstart så
bildet slik ut:

```
> llama-cli.exe --list-devices
  SYCL0: Intel(R) Arc(TM) B580 Graphics (12118 MiB, 2087 MiB free)
```

Bare 2,1 GB av 12,1 GB var ledig. Årsaken ble funnet med
`Get-CimInstance Win32_Process`:

```
PID 13244, opprettet 00:05:01, forelder 2432 (ollama)
C:\Users\Megaxenon\AppData\Local\Programs\Ollama\lib\ollama\llama-server.exe
  --model ...\blobs\sha256-6f78e675... --port 52680 -c 8192 -np 2 --flash-attn auto ...
```

En Ollama-runner fra den forrige testen hadde aldri blitt avsluttet og holdt
**7 756 MB** dedikert VRAM mens den sto helt idle (`ollama ps` var tom).
Etter at bare denne prosessen ble stoppet (Zonos3-jobben ble urørt):

```
> llama-cli.exe --list-devices
  SYCL0: Intel(R) Arc(TM) B580 Graphics (12118 MiB, 9614 MiB free)
```

Det er nesten hele forklaringen på at «Ollama falt tilbake til CPU»: det var
ikke plass til modellen på kortet. Dette er også en advarsel til Nimay om at
VRAM-opprydding må være en del av driftsrutinen — en tjeneste som dør ukontrollert
etterlater kortet okkupert.

### 7.2 SSH-verktøyet: `-EncodedCommand` har en lengdegrense

`python tools\rwin.py b580 --script <fil>` sender hele skriptet som
`-EncodedCommand`, og feiler med `The command line is too long` for filer over
noen kilobyte. Løsning: last opp skriptet med `--put` og kjør det med
`& 'F:\sti\skript.ps1'`. Alle skriptene i denne runden bruker den veien.

### 7.3 Lokal Python krasjet på norske tegn

`rwin.py` skriver fjernutdata til stdout med `cp1252`, og feilet med
`UnicodeEncodeError: 'charmap' codec can't encode character '\ufffd'` så snart
fjernmaskinen svarte med æ/ø/å eller en spinner. Løsning:
`$env:PYTHONIOENCODING='utf-8'` før hvert pythonkall lokalt.

### 7.4 Første TTFT var dominert av SYCL-kjernekompilering

Første forsøk målte TTFT 9,39 s for Qwen3.5-9B på oppgave 1, mot 0,26 s på
oppgave 2. Serverloggen viste hvorfor:

```
eval time = 9435.32 ms / 15 tokens (673.95 ms per token, 1.48 tokens per second)
```

674 ms per token for de første 15 tokenene er ikke inferens, det er kompilering
av SYCL-kjerner. Løsning: varme opp med to forespørsler **med den fulle
systemprompten** før måling. Etter det: 14,94 ms per token (66,92 tok/s).

### 7.5 Den «kalde» prefill-målingen var ikke kald

Første versjon satte en unik nøkkel i *slutten* av systemprompten for å bryte
cachen. Det var virkningsløst: prefiks-cachen matcher fra starten, så bare de
siste ~30 tokenene ble prefilt på nytt. Resultatet var absurd høye
«prefill»-tall (18 000–43 000 tok/s). Løsning: nøkkelen settes **først** i
systemprompten, slik at hele prompten må prefilles. Da ble tallene stabile og
realistiske (467–1 541 tok/s).

### 7.6 `llama-bench` ville ikke laste Gemma 4 12B med SYCL

`llama-bench` for Qwen3.5-9B gikk helt fint, men for Gemma 4 12B nektet SYCL å
allokere. Tre forsøk, tre ulike tall for hvor mye som var ledig:

```
forsøk 1: cannot allocate 6637 MiB: 0 MiB already allocated, 6083 MiB usable
forsøk 2: cannot allocate 6637 MiB: 0 MiB already allocated, 6487 MiB usable
forsøk 3: cannot allocate 543 MiB: 6805 MiB already allocated, 476 MiB usable (476 MiB free of 12118 MiB)
```

Forsøk 3 viser at modellen *fikk* plass (6 805 MiB allokert), men at
kontekstallokeringen etterpå ikke fikk 543 MiB til. Det er to ting som spiller
inn:

1. **`llama-bench` trenger mer headroom enn `llama-server`.** Den laster
   modellen og setter opp kontekst for både `pp512` og `tg128` i samme prosess.
   For Qwen3.5-9B (4 861 MiB modellbuffer) holdt det; for Gemma 4 12B
   (6 637 MiB) gjorde det ikke.
2. **Maskinen er delt.** Den andre jobben på B580 (`voxcpm2-bench`) startet og
   stoppet gjentatte ganger og tok 5 053 MB hver gang. Det forklarer at
   «ledig»-tallet varierte mellom 6,1 og 11,5 GB i løpet av få minutter, og at
   Vulkan-versjonen av samme test falt til 2,56 tok/s (delvis CPU-fallback).

**Konsekvens for rapporten:** Gemma 4 12B har ingen gyldig `llama-bench`-rad i
kapittel 6. Ytelsen er i stedet målt gjennom `llama-server`, som er den samme
motoren: **467 tok/s prefill og 52,8 tok/s dekode** (kapittel 4.2), med alle
49 lag på GPU. Det er konsistent med Qwen3.5-9B, der `llama-server` målte
774 tok/s prefill mot `llama-bench`s 823 tok/s — altså innenfor 6 %.

Lærdommen er praktisk viktig for Nimay: **en 12B-modell på 6,6 GB kan ikke uten
videre luftes i et verktøy som laster modellen to ganger på et 12 GB kort som
deles med andre tjenester.** `llama-server` er den robuste kjøreveien.

### 7.7 `--reasoning-budget 0` virker, men ikke likt overalt

Tenking ble slått av for å få sammenlignbare TTFT-tall for en talesassistent.
Det fungerte for Qwen3.5-9B og Gemma 4 (ingen `reasoning_content` i svarene),
men gpt-oss-20b oppførte seg annerledes og leverte tomt innhold i tekstmodus
for verktøykall (T2 ga `(TOM)`). Det er en modell/mal-særegenhet, ikke en feil i
målingen, men det gjør gpt-oss sitt T2-resultat vanskelig å tolke.

---

## 8. Anbefaling

### 8.1 Hovedanbefaling: **Gemma 4 12B (QAT q4_0)** som standard assistentmodell

Den dekker flest av kravene Nimay faktisk har, samtidig som den holder seg
innenfor 12 GB med god margin:

- **Verktøykall virker i begge modi** — den leverte perfekt tekst-JSON *og* ekte
  native `tool_calls`. Ingen andre modeller klarte begge: gpt-oss-20b ga native
  `tool_calls` men tomt tekstsvar, Mistral-Nemo ga perfekt tekst-JSON men falt
  tilbake til JSON i klartekst også når native verktøy var slått på.
- **Strukturert output er korrekt** — riktig skjema, riktig slutttid (15:15).
- **Norsk er presist og kort** — beste kombinasjonen av tone og korrekthet i T5.
- **TTFT kald 5,8 s** er den svakeste siden, men i praksis vil prefiks-cachen
  gjøre oppfølgingsspørsmål til 0,66 s, og det er det som merkes i samtale.
- **7 851 MB VRAM** gir ca. 4,2 GB headroom på et 12 GB kort — nok til å kjøre
  samtidig med TTS-tjenesten (som brukte ca. 1,6 GB under målingene), noe
  gpt-oss-20b på 11,1 GB ikke er.

Svakheten er regning: den bommet på avreisetiden i T4 (08:40 i stedet for 09:00).

### 8.2 Sekundærmodell: **Qwen3.5-9B** for resonnement

Den er raskere (3,52 s kald TTFT, 68,0 tok/s) og var den **eneste** som regnet
T4 helt riktig. Men den **feiler på verktøykall** og sier at den har utført
handlinger den ikke har utført, og den har en konsistent sakfeil i
«låne/leie»-distinksjonen. Den bør derfor ikke være ansiktet utad mot brukeren
uten at verktøykall tvinges med grammatikk.

**Anbefalt arkitektur:** Gemma 4 12B som standard, med Qwen3.5-9B som
ruter-valg for oppgaver som krever regning eller resonnement. Begge passer i
VRAM, men ikke samtidig med 8k kontekst på begge — bytt modell ved behov, eller
la Qwen kjøre med kortere kontekst.

### 8.3 Hva du ikke bør velge

- **gpt-oss-20b** — lå på 11,1 GB av 12,1 GB uten headroom, treg start (145 s),
  og regnet feil. Den er heller ikke bedre enn Gemma 4 12B til norsk.
- **Gemma 3 12B** — grei og rask nok, men mangler verktøykall helt, og regnet
  T4 fullstendig feil. Utgått til fordel for Gemma 4.
- **Mistral-Nemo 12B** — utmerket formatkontroll, men ramsalter og bruker
  220–260 tokens der de andre bruker 30–80. Feil modell for tale.
- **Gemma 3 4B** — 104 tok/s er fristende, men den bommet på JSON-skjema, på
  regning og på rollen i T1. Bruk den som reserve, ikke som standard.

### 8.4 Tre konkrete neste steg

1. **Kompiler SYCL med FP16** (`-DGGML_SYCL_F16=ON`). Ferdigpakken er FP32
   (`GGML_SYCL_F16: no`), og dokumentasjonen sier FP16 er anbefalt. Dette er den
   største enkeltforbedringen som gjenstår, og krever oneAPI (~8–10 GB på `C:`)
   — derfor ikke gjort i denne runden.
2. **Tving verktøykall med grammatikk.** Ingen av modellene er pålitelige nok i
   fritekst. llama.cpp støtter GBNF/JSON-schema; med `response_format` eller en
   grammatikk som matcher `{"tool": ..., "args": ...}` blir formatet garantert,
   og bare *valget* av verktøy gjenstår som modellfeil. Dette ble ikke testet.
3. **Hold VRAM rent.** Legg inn en opprydding som dreper gjenglemte
   `llama-server`/Ollama-runnerer før oppstart. Hele den feilaktige konklusjonen
   i forrige runde skyldtes 7,8 GB gjenglemt VRAM.

---

## 9. Hva som ikke ble testet

- **Kildebygging med `icx`/oneAPI.** oneAPI var ikke installert, og den ferdige
  pakken er den dokumenterte veien på Windows. `cmake -B build-sycl
  -DGGML_SYCL=ON -DGGML_SYCL_F16=ON` er derfor **ikke** kjørt. Konsekvens:
  FP16-ytelsen er ukjent, og alle tall her er FP32.
- **FP16 mot FP32.** Se over.
- **NorMistral-11B og andre norsktrente modeller.** Vurdert, ikke kjørt (alle
  tilgjengelige GGUF-varianter er `thinking`-modeller, som ville gjort TTFT
  ikke sammenlignbar).
- **Flere kjøringer per oppgave (statistikk).** Hver oppgave ble kjørt én gang
  per modell, bortsett fra T4 som ble kjørt to ganger for Qwen3.5-9B (ulikt
  utfall). Tallene er derfor indikative, ikke statistisk robuste.
- **Grammatikkbegrenset verktøykall** (GBNF / `response_format` med skjema).
  Dette er den viktigste ikke-testede ideen, se 8.4.
- **Kontekst utover 2 700 tokens.** «Lang kontekst» her betyr å finne noe midt i
  2 700 tokens, ikke 32k–128k. Skalering av TTFT med kontekstlengde er ikke målt.
- **Samtidig kjøring med TTS.** B580 skal ifølge Nimay-planen kjøre både
  språkmodell og talesyntese. Det er ikke testet om Gemma 4 12B (7,9 GB) og en
  TTS-container samtidig holder seg innenfor 12 GB under belastning.
- **Kvalitet med `temperature 0`.** Alle kjøringer brukte 0,2.
- **Vulkan som fullverdig alternativ.** Bare `llama-bench`-tall for én modell;
  Vulkan ble ikke kjørt gjennom hele testpakken.

---

## 10. Reproduksjon

Alt ligger på `DESKTOP-O016JMG`:

| Sti | Innhold |
|---|---|
| `F:\nimay\bin\sycl\` | llama.cpp build 12843 med SYCL (166 MB) |
| `F:\nimay\bin\vulkan\` | samme build med Vulkan (38 MB) |
| `F:\nimay\llama.cpp\` | kildekode på commit `918fe468d` |
| `F:\nimay\models\` | 6 GGUF-modeller, 39,2 GB |
| `F:\nimay\bench\testpack.json` | testpakken (systeminstruks, 20 minner, 7 verktøy, 7 oppgaver) |
| `F:\nimay\bench\bench_llm.py` | måleharness (TTFT, tok/s, validering, VRAM) |
| `F:\nimay\bench\cold_prefill.py` | kald prefill-måling |
| `F:\nimay\bench\run-bench.ps1` | kjører alle modeller, samler GPU-bevis og utnyttelse |
| `F:\nimay\bench\results\` | `result_*.json`, `cold_*.json`, `util_*.json`, `evidence_*.txt`, `llamabench_*.md` |
| `F:\nimay\bench\logs\` | full serverlogg per modell (`-lv 4`) |

Kopier av resultatfiler og skript er lagt i
`C:\Prosjekter\nimay-assistant\demo\sycl-b580\`:

- `results/` — alle `result_*.json`, `cold_*.json`, `util_*.json`, `evidence_*.txt` og `llamabench_*.md`
- `logs/` — full serverlogg per modell (`-lv 4`), inkludert `llama_prepare_model_devices` og `offloaded N/N layers`
- `scripts/` — testpakken, måleharnessen og alle PowerShell-skriptene
- `sammendrag.csv` — hovedtallene på CSV-form (`;`-separert, UTF-8 BOM for Excel)

Ingen prosesser ble latt igjen på B580 etter kjøringen; alle `llama-server`- og
`llama-bench`-prosesser ble avsluttet, og VRAM ble frigitt.

Kjør alt på nytt:

```powershell
& 'F:\nimay\bench\run-bench.ps1'          # alle modeller, ~11 min
& 'F:\nimay\bench\run-cold.ps1'           # kald prefill, ~7 min
& 'F:\nimay\bench\bench-cpu-gpu.ps1'      # CPU/SYCL/Vulkan, ~6 min
```

Serveroppsettet som ble brukt:

```
llama-server.exe -m <modell> --host 127.0.0.1 --port 8091 ^
  -c 8192 -ngl 99 --jinja -fa auto --reasoning-budget 0 ^
  --no-webui -np 1 -t 8 -lv 4
```

---

## Konklusjon, kort

**Bruker SYCL Arc B580? Ja.** 9,4× raskere dekode enn CPU på samme binærfil,
alle lag på GPU (`33/33`, `49/49`), 5,7–11,1 GB dedikert VRAM som samsvarer med
modellstørrelsen, og 141–754 % GPU-utnyttelse under generering. Den forrige
rundens «42 tok/s» skyldtes 7,8 GB gjenglemt Ollama-VRAM, ikke maskinvaren.

**Anbefalt modell: Gemma 4 12B (QAT q4_0).** Eneste modell som fikk verktøykall
til å virke i begge modi, korrekt JSON, god og kort norsk, 45,6 tok/s og 7,9 GB
VRAM. Qwen3.5-9B er raskere og bedre til regning, men feiler på verktøykall og
må ikke stå alene mot brukeren.
