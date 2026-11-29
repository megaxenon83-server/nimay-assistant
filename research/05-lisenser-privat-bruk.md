# 05 — Lisenser: tillater de privat familiebruk?

**Prosjekt:** Nimay — lokal, norsk, familiebasert AI-assistent (én husstand, privat bruk, ingen distribusjon, ingen kommersialisering)
**Dato:** 28. november 2026
**Spørsmålet som faktisk skal besvares:** Kan familien kjøre disse modellene lokalt og generere tale til **eget bruk** — assistentens svar, opplesing, påminnelser — uten å selge, distribuere, hoste API for andre eller publisere vektene?

**Metode:** Jeg har hentet og lest **hele lisensfilene** ord for ord fra `huggingface.co/<repo>/raw/main/...`, ikke README-sammendrag. I tillegg er HF-API-metadata (`gated`, `cardData`, `siblings`) sjekket for å avklare gated-status og hvilke lisensfiler som faktisk ligger i repoet. Ingenting er lastet ned, installert eller endret.

**Konvensjoner:**
- `SITAT` = ordrett udrag fra lisensen, med paragrafhenvisning og URL.
- `UBEKREFTET` = jeg har ikke kunnet lese primærkilden, og påstanden bygges derfor ikke på.
- `TVETYDIG` = lisensen kan leses på to måter, og jeg sier hva tvilen består i.
- «Husstanden» = de personene som bor i hjemmet og bruker assistenten. Det er denne kretsen analysen gjelder.

---

## 0. De fire viktigste konklusjonene

1. **Fish Audio Drama 3 er den eneste modellen som uttrykkelig nevner akkurat vårt brukstilfelle i lisensen.** Fish Audio Community License §III(c) sier at en assistents oppleste svar *ikke* er en «Hosted Service»: *«generating speech for content that You create, select, or control, or that Your own product generates (for example, narration, dubbing, game or app characters, or an assistant's spoken replies)»*. Det er den sterkeste teksten vi har funnet i hele kartleggingen.

2. **Alle fire Fish/Higgs-lisenser tillater privat familiebruk, og de sier det eksplisitt** — ikke bare ved å utelate kommersielle tilfeller. Fish: *«such as personal use (i.e., hobbyist)»*. Higgs: *«such as personal use (i.e., hobbyist projects)»*. Risikoen ligger ikke i *om* vi får bruke modellene, men i **bruksrestriksjonene** (stemmekloning av andre, vannmerker) og i **hva som skjer hvis virksomheten vokser ut av husstanden**.

3. **Higgs TTS 2 er feilaktig blitt omtalt som non-commercial.** Lisensen er en Meta Llama 3-avledet community-lisens **uten** ikke-kommersiell begrensning; eneste terskel er >100 000 årlige aktive brukere. Det er en *korreksjon* til `01-tts-landskap.md`, som lister den som «Non-commercial». Prisen for den gode lisensen er at modellen **ikke kan norsk** (`en, zh, de, ko`).

4. **`NbAiLab/nb-tts-voxcpm2-voices-2607` finnes ikke offentlig.** HF-API svarer HTTP 401, og NbAiLab har ingen VoxCPM-modell i det hele tatt. NbAiLabs eneste TTS-modell er `salmon-f5-tts-north-sami` — **nordsamisk**, ikke norsk bokmål, og CC-BY-NC-4.0. Det finnes heller ingen norsk VoxCPM2-finjustering i community.

---

## 1. Fish Audio S2 Pro — `fishaudio/s2-pro`

**Lisens:** Fish Audio Research License Agreement (FARL), sist oppdatert 7. mars 2026.
**Kilde:** https://huggingface.co/fishaudio/s2-pro/raw/main/LICENSE.md

### 1.1 Er privat, ikke-kommersiell bruk i én husstand tillatt? — **JA, uttrykkelig**

Lisensen definerer selv hva ikke-kommersielt er, og nevner «personal use» som eksempel:

> **§II:** «"Non-Commercial Purpose" means any purpose other than a Research Purpose that is not primarily intended for commercial advantage or monetary compensation to You or others, such as personal use (i.e., hobbyist) or evaluation and testing.»

Selve rettighetsgivningen er vid nok:

> **§II:** «Fish Audio grants You a non-exclusive, worldwide, non-transferable, non-sublicensable, revocable and royalty-free limited license … to use, reproduce, distribute, and create Derivative Works of, and make modifications to, the Fish Audio Materials for any Research or Non-Commercial Purpose.»

**Merk:** «personal use» er *uttrykkelig nevnt* — dette er ikke et tilfelle hvor privat bruk bare er utelatt fra en kommersiell definisjon og må tolkes inn. Det er den sterkeste formen for tillatelse man kan få i en slik lisens.

### 1.2 Er generering av tale til eget bruk tillatt? — **JA**

Rettigheten dekker «use» og «modifications», og output er eksplisitt regulert til vår fordel:

> **§IV(c)(iii):** «you own any outputs generated from the Models or Derivative Works to the extent permitted by applicable law.»

Det er ingen begrensning på antall genereringer, ingen volumterskel og ingen krav om at output må være «research».

### 1.3 Krav om å oppgi eller merke AI-generert innhold? — **NEI i selve lisensen, men TVETYDIG på grunn av AUP**

Attribusjonsplikten i FARL er **betinget av distribusjon**, ikke av bruk:

> **§IV(a):** «**If You distribute or make available** the Fish Audio Materials or a Derivative Work **to a third party, or a product or service that uses any portion of them**, You shall: (i) provide a copy of this Agreement … (iii) prominently display "Built with Fish Audio" on a related website, user interface, blogpost, about page, or product documentation.»

En husstand som kjører modellen lokalt distribuerer ingenting og gjør ingen tjeneste tilgjengelig for tredjepart. **Attribusjonsplikten utløses derfor ikke.** Det er ingen plikt i lisensen til å merke lyden som AI-generert.

**MEN — og dette er en reell usikkerhet:** §IV(b) trekker inn et dokument jeg ikke har fått lest:

> **§IV(b):** «Your use of the Fish Audio Materials and Derivative Works, including any output or results … must comply with applicable laws and regulations … and adhere to **Fish Audio's Acceptable Use Policy, which is hereby incorporated by reference**.»

Lisensen oppgir ingen URL til denne policyen. Jeg forsøkte `https://fish.audio/terms/acceptable-use/`, som svarer **404**. Jeg kan derfor ikke utelukke at AUPlan inneholder krav om merking eller forbud som FARL selv ikke nevner. **Dette er den ene uavklarte forpliktelsen i S2 Pro-lisensen.** (Se også pkt. 6.)

### 1.4 Forbud mot visse bruksområder? — **Få i lisensen selv; de viktige ligger i den uleste AUP**

Det som *står* i FARL:

> **§IV(b), siste ledd:** «you will not use the Fish Audio Materials or Derivative Works, or any output or results … to create or improve any foundational generative AI model (excluding the Models or Derivative Works).»

Altså: vi kan ikke bruke S2 Pro-output til å trene eller forbedre en annen grunnmodell. For en familieassistent er dette uten praktisk betydning.

> **§IV(c)(i):** «No trademark licenses are granted … you may not use any name or mark owned by or associated with Fish Audio … except as required under Section IV(a).»

**Viktig nyanse:** I motsetning til Drama 3 (se 2.4) inneholder **FARL ingen egen paragraf om stemmekloning eller impersonation**. Forbudet mot å etterligne en navngitt persons stemme finnes — hvis det finnes — i Acceptable Use Policy, som jeg ikke fikk lest. Dette er en svakhet i S2 Pro-lisensen sett fra vårt ståsted: vi vet ikke hva vi har akseptert.

### 1.5 Gated tilgang — hva står i aksepten?

Her er metadataene motstridende, og det er verdt å være presis:

| Felt (HF-API) | Verdi |
|---|---|
| `gated` | **`false`** |
| `cardData.extra_gated_prompt` | «You agree to not use the model to generate contents that violate DMCA or local laws.» |
| `cardData.extra_gated_fields` | `"Country": country`, `"Specific date": date_picker`, **`"I agree to use this model for non-commercial use ONLY": checkbox`** |

**Tolkning:** Repoet er **ikke** sperret bak en klikk-vegg i dag (`gated: false`) — vektene kan lastes ned uten å huke av noe. Men model card-en **erklærer** likevel en aksept, og den inneholder en formulering som er *strengere* enn lisensen:

- Lisensen sier: bruk er tillatt for «Research or Non-Commercial Purpose», og kommersiell bruk krever egen avtale.
- Avkrysningsboksen sier: **«non-commercial use ONLY»**.

For husstanden betyr forskjellen ingenting — privat familiebruk er ikke-kommersielt etter begge formuleringer. Men formuleringen «ONLY» fjerner ethvert tolkningsrom for småskala kommersiell bruk senere. **Vi bør behandle avkrysningen som en reell forpliktelse selv om den ikke håndheves teknisk.**

### 1.6 Svarer S2 Pro på spørsmålet vårt?

**Ja, med to forbehold:** (a) vi har ikke lest AUPlan som lisensen inkorporerer, og (b) modellen er 4,56 mrd parametere / 11 GB repo og beskrevet med SGLang/CUDA-vei — den er praktisk tung for Arc B580 (12 GB). Lisensspørsmålet er ikke det som stopper S2 Pro for oss; det er maskinvaren.

---

## 2. Fish Audio Drama 3 — `fishaudio/drama-3`

**Lisens:** **Fish Audio Community License Agreement, Version 1.0 (FACL v1.0)**, sist oppdatert 13. oktober 2026.
**Kilde:** https://huggingface.co/fishaudio/drama-3/raw/main/LICENSE
**Merk:** `LICENSE.md` finnes **ikke** i dette repoet (HTTP 404). Lisensfilen heter `LICENSE`. Dette er en annen lisens enn S2 Pro — ikke en versjon av samme.

### 2.1 Er privat, ikke-kommersiell bruk i én husstand tillatt? — **JA, uttrykkelig**

Samme definisjon som hos S2 Pro, ord for ord:

> **§II:** «"Non-Commercial Purpose" means any purpose other than a Research Purpose that is not primarily intended for commercial advantage or monetary compensation to You or others, such as personal use (i.e., hobbyist) or evaluation and testing.»

Og Drama 3 er i tillegg **mer** sjenerøs: den gir en gratis kommersiell lisens under en omsetningsterskel.

> **§III(a):** «… to use, reproduce, distribute, and create Derivative Works of, and make modifications to, the Fish Audio Materials for a Commercial Purpose, **but only while Your Annual Revenue is less than USD 500,000** (the "Revenue Threshold").»

For en husstand uten omsetning er vi altså langt innenfor selv den kommersielle sonen. Det gjør Drama 3 til den mest romslige Fish-lisensen.

### 2.2 Er generering av tale til eget bruk tillatt? — **JA, og eksplisitt navngitt**

Dette er det viktigste sitatet i hele rapporten. FACL definerer hva som regnes som «Hosted Service» (som krever egen avtale), og **unntar uttrykkelig en assistents oppleste svar**:

> **§III(c):** «"Hosted Service" means making the Fish Audio Materials or Derivative Works available to third parties so that they can generate speech … **None of the following is a Hosted Service:** (1) generating speech for content that You create, select, or control, or that Your own product generates (for example, narration, dubbing, game or app characters, **or an assistant's spoken replies**), and delivering that speech in or with Your products or services …»

Fish Audio har altså skrevet ned nøyaktig Nimays brukstilfelle — assistentens egne talesvar — og plassert det utenfor det som krever egen avtale. Dette er ikke en tolkning fra min side; det står i klartekst.

### 2.3 Krav om å oppgi eller merke AI-generert innhold? — **NEI for privat bruk**

> **§IV(a):** «**If You distribute** a copy of the Fish Audio Materials or a Derivative Work to a third party, You shall (i) provide a copy of this Agreement … If You distribute or make available the Fish Audio Materials or a Derivative Work, or a product or service that uses any portion of them, You shall prominently display "Built with Fish Audio" …»

Igjen: plikten er betinget av distribusjon. Ingen plikt til å merke lyden som syntetisk i privat bruk.

Det som *kan* bli relevant er vannmerke-vernet (se 2.4, punkt iv): vi har ikke lov til å fjerne et eventuelt proveniensmerke.

### 2.4 Forbud som er relevante for en assistent — **her er de faktisk listet**

Til forskjell fra S2 Pro har Drama 3 restriksjonene **skrevet inn i selve lisensen** i stedet for å delegere dem til en AUP:

> **§IV(b):** «You will not use the Fish Audio Materials or Derivative Works, or any output or results … to: (i) **generate speech that imitates the voice of an identifiable natural person without that person's prior consent** (or, for a minor, the consent of a parent or legal guardian, and for a deceased person, the consent of the holder of the relevant rights) or another legal right to do so; (ii) **impersonate any person or organization in order to deceive, defraud, or harass**, or to place calls in violation of applicable telemarketing or robocall laws; (iii) generate sexual content involving a minor or a voice presented as a minor's, or using the voice of any real person without that person's consent; or (iv) **intentionally remove, disable, circumvent, or obscure any watermark or provenance signal** applied by the Fish Audio Materials (ordinary editing, mixing, compression, or format conversion of output that is not intended to remove such a signal is not a breach of this clause (iv)).»

Praktisk oversatt til husstanden:

| Vi kan | Vi kan ikke |
|---|---|
| Klone **egne** stemmer (samtykke gis av oss selv) | Klone en venn, slektning, kollega, skuespiller eller politiker uten deres samtykke |
| Bruke stemmer til påminnelser, opplesing, assistentsvar | Bruke en klonet stemme til å lure noen — selv «på tull» internt |
| Konvertere/komprimere lyd (mp3, opus, normalisering) | Fjerne eller svekke et vannmerke bevisst |

Merk at §IV(b) også forbyr å bruke output til å trene **tale-/stemmemodeller**:

> **§IV(b), siste ledd:** «you will not use the Fish Audio Materials … to create, train, distill, or improve any foundational generative AI model or any speech, audio, or voice generation model (excluding the Models or Derivative Works). This does not restrict training models solely to detect synthetic audio, verify watermarks, or prevent spoofing.»

(Unntaket for sporings-/deteksjonsmodeller er en detalj vi ikke trenger, men det viser at lisensen er gjennomtenkt.)

Og én plikt som bare gjelder hvis vi slipper andre til:

> **§IV(b):** «**If You make voice cloning or other speech generation using the Fish Audio Materials or Derivative Works available to third parties**, You must bind them, by enforceable terms, to restrictions at least as protective as those in this Section IV(b).»

Privat husstand = ingen tredjeparter = plikten utløses ikke. **Men dette er den bestemmelsen som gjør at vi ikke kan la en nabo eller et barns venn «bare prøve» assistenten med stemmekloning, uten å tenke på det.**

### 2.5 Gated tilgang

`gated: false`. Ingen `extra_gated_prompt` og ingen avkrysningsfelt i model card-metadataene. Drama 3 er altså helt åpen — til forskjell fra S2 Pro, som erklærer en aksept.

### 2.6 Metadata-inkonsistens i repoet (verdt å vite)

`cardData` i Drama 3-repoet sier:

```
"license": "other",
"license_name": "fish-audio-research-license",
"license_link": "LICENSE.md"
```

Men `LICENSE.md` finnes ikke (404), og filen `LICENSE` inneholder **FACL v1.0**, ikke Research License. FACL §IV(h) løser konflikten selv:

> **§IV(h):** «Fish Audio Materials are licensed under the version with which Fish Audio released them, as stated in the license file accompanying them…»

**Konklusjon:** Det er **filen i repoet** som gjelder — FACL v1.0 — ikke etiketten i model card-en. Etiketten er sannsynligvis rester fra en tidligere utgivelse. Dette er ikke en risiko for oss, men det er grunnen til at man ikke kan lese lisens ut fra `license_name`-feltet alene.

### 2.7 En detalj om kodeken

> **§V, «Model(s)»:** «… including Fish Audio Drama 3 and, solely for use with Fish Audio Drama 3 and its Derivative Works, the audio codec that Fish Audio provides for use with Fish Audio Drama 3 (**including the copy of that codec distributed with Fish Audio S2-Pro**).»

Kodeken som ligger i S2 Pro-repoet er altså lisensiert under FACL når den brukes sammen med Drama 3. Samme fil kan dermed ha to lisenser avhengig av hvilken modell den brukes med. Praktisk detalj, men den forklarer hvorfor S2 Pro-vektene uttrykkelig er holdt utenfor FACL:

> **§V, «Fish Audio Materials»:** «Model weights that Fish Audio makes available under a different license (for example, the Fish Audio S2-Pro weights under the Fish Audio Research License) are not Fish Audio Materials, even if the Software can run them…»

---

## 3. Boson Higgs TTS 3 — `bosonai/higgs-tts-3-4b`

**Lisens:** Boson Higgs TTS 3 Research and Non-Commercial License Agreement, sist oppdatert 8. juli 2026.
**Kilde:** https://huggingface.co/bosonai/higgs-tts-3-4b/raw/main/LICENSE

### 3.1 Tillater lisensen privat familiebruk? — **JA, uttrykkelig**

> **§II:** «Boson grants You a non-exclusive, worldwide, non-transferable, non-sublicensable, royalty-free, limited license … to use, reproduce, distribute, copy, create Derivative Works of, and make modifications to the Higgs Materials **solely for a Research Purpose or a Non-Commercial Purpose**.»

> **§II:** «"Non-Commercial Purpose" means any purpose other than a Research Purpose that is not primarily intended for commercial advantage or monetary compensation, **such as personal use (i.e., hobbyist projects)** or short-term evaluation and testing.»

Igjen: «personal use» står der. Ikke bare utelatt — **nevnt**.

Lisensen er likevel eksplisitt om at den ikke er åpen kildekode, og det er verdt å ha med seg når man sammenligner med VoxCPM2:

> **§I:** «For clarity, this Agreement is a research and non-commercial source-available model license and is not an open source license.»

Og §IV(e) bekrefter at personlig bruk er en kategori de har tenkt på:

> **§IV(e):** «This Section IV(e) applies only to Licensees that (i) distribute or make available the Higgs Materials … It **does not apply to individual hobbyist or personal Non-Commercial use**, or to a Digital Creator's creation and publication of Creator Content within the scope of Section II-A.»

### 3.2 Hva sier «Creator Use Grant» nøyaktig — og trenger vi den?

Dette er den delen som lett misforstås, så jeg skiller presist.

> **§II-A:** «In addition to the license in Section II, and notwithstanding Section III, Boson grants Digital Creators a non-exclusive … license … to use the Higgs Materials to create, reproduce, publish, distribute, and **monetize Creator Content**, subject to the terms of this Agreement … and to the Creator Acknowledgment requirement in Section II-A(b).»

> **§II-A(a):** «This grant covers using the Higgs Materials to generate audio for creative works — including podcasts, videos, audiobooks, social media posts, and similar creative content — and publishing and monetizing that content on channels You own or control, whether personal or commercial.»

> **§II-A(b):** «**For any Creator Content You publish under this grant**, You must acknowledge Boson AI's Higgs Audio in at least one of the following ways: (i) In the audio itself — for example, "This audio was created with Boson AI's Higgs Audio."; or (ii) In the accompanying text, displayed prominently together with the content …»

**Dette er nøkkelen:** Creator Use Grant er en **publiseringslisens for innhold som legges ut**. Den er laget for podkastere og youtubere som vil tjene penger på innholdet.

- Familien publiserer **ingenting**. Vi lager tale som spilles av i huset.
- Derfor er Creator Use Grant **ikke den bestemmelsen som gir oss rettighetene våre** — det er §II (Non-Commercial Purpose).
- Og derfor er **krediteringskravet i §II-A(b) ikke utløst**. Det gjelder bare «for any Creator Content You publish under this grant».

**Dekker den en familie som lager tale til eget bruk?** Nei — den dekker ikke behovet vårt, men vi trenger den heller ikke. Den blir først relevant den dagen noen i husstanden legger ut en podkast eller video med Higgs-stemme. Da slår krediteringskravet inn, og det er enkelt å oppfylle.

### 3.3 Krav om kreditering ellers? — **Bare ved distribusjon**

> **§IV(a):** «**If You distribute or make available** the Higgs Materials or any Derivative Work to a third party, **or make available any permitted non-commercial application, demonstration, repository, or service** that uses any portion of the foregoing, You shall: (i) provide a copy of this Agreement … (ii) retain the following attribution notice within a "NOTICE" text file … (iii) for public-facing applications or demonstrations, make a reasonable attribution such as: "Built with Higgs TTS 3 licensed from Boson AI USA, Inc." …»

«make available any permitted non-commercial application … to a third party» er den formuleringen som kunne truffet oss hvis vi delte assistenten. En assistent som kjører på familiens egne maskiner og bare brukes av husstanden er ikke «made available to a third party».

Konklusjon: **ingen krediteringsplikt for ren privat bruk.** Skulle vi en dag legge Nimay ut på GitHub eller gi den til en venn, må «NOTICE»-fil og «Built with Higgs TTS 3»-attribusjon på plass.

### 3.4 «Embedding in a product or application» — gjelder forbudet oss?

Dette var et av hovedspørsmålene, og svaret krever at man leser hele setningen, ikke bare ordet «application»:

> **§II-A(c):** «This grant covers creating and publishing Creator Content. It does not cover, and a separate written commercial license from Boson is required for, each of the following: … (iii) **embedding or integrating the Higgs Materials in a product, application, or service made available to third parties** (including a text-to-speech, voice-generation, dubbing, or content-creation product or service).»

> **§III, «Commercial Purpose»:** «… (i) production use, hosted use (including via an API, SaaS offering, plug-in, or end-user application), or **any use made available to end users outside Your organization** …»

**Forbudet er kvalifisert.** Det gjelder embedding i en applikasjon **som gjøres tilgjengelig for tredjeparter** — ikke enhver applikasjon. En assistent som kun brukes av husstanden er ikke gjort tilgjengelig for tredjeparter.

**Men her er en reell TVIL jeg vil flagge:** Lisensen definerer ikke «third parties», og «Your organization» er et begrep som passer dårlig på en familie. To lesninger er mulige:

- **Lesning A (den naturlige):** «You» = husstanden/familiemedlemmet som aksepterte lisensen. Ektefelle og barn er ikke «tredjeparter» — de er husstanden. Appen er dermed intern, og forbudet treffer ikke.
- **Lesning B (den formalistiske):** bare den som aksepterte lisensen er «You». Alle andre, også ektefellen, er «third parties», og en assistent på flere enheter blir «made available to a third party».

Jeg mener **lesning A er klart mest sannsynlig** — lisensen nevner «personal use (i.e., hobbyist projects)» som en tillatt kategori, noe som forutsetter at privatpersoner får bruke den, og en hobbyist som ikke kan la familien bruke resultatet ville være en meningsløs lisens. Men jeg kan ikke *bevise* det, og det er den ene setningen i Higgs TTS 3 hvor en advokat mot oss kunne plante en tvil. Risikoen er lav fordi Boson neppe fører sak mot en familie, men den er ikke null.

### 3.5 Forbud som er relevante for en assistent

| § | Forbud | Relevant for oss? |
|---|---|---|
| **IV(b)(ii)** | «use the Higgs Materials or any output to generate audio that **impersonates, clones, simulates, or imitates any real person** … **without that person's explicit, verifiable consent**» | **JA — dette er hovedforbudet.** Egne stemmer: ja. Andres stemmer: nei, uten samtykke. |
| **IV(b)(iii)** | Innhold «intended to defraud, harass, stalk, threaten, defame, or deceive» | Nei, med mindre vi bruker assistenten til å lure noen |
| **IV(b)(vii)** | «make **public-facing** synthetic audio, telephony, advertising, political, endorsement, or other high-risk content without clear and conspicuous disclosure that the content is AI-generated or synthetic **where required by law or where a reasonable person would otherwise be misled**» | **Ikke i huset** (ikke «public-facing»), men **JA hvis lyden deles utenfor hjemmet** |
| **IV(b)(viii)** | «remove, obscure, alter, or fail to reproduce any copyright, trademark, attribution, **watermark, provenance signal**, or other proprietary notice» | Ja, i den forstand at vi ikke skal fjerne vannmerker |
| **IV(b)(i)** | Bruke output til å trene eller forbedre «any foundational generative AI model … or any speech, audio, or voice generation model» | Nei, ikke aktuelt for oss |
| **IV(b)(x)** | «bring any legal action, claim, charge, or demand challenging Boson's ownership of, or rights in, the Higgs Materials» | Uvanlig klausul. Betyr at vi ikke kan saksøke Boson over eierskapet. Uten praktisk betydning, men verdt å merke seg. |

Merk også «No Third-Party Rights Granted»-avsnittet i §IV(b): lisensen gir **ingen** rettigheter til tredjeparts stemmer eller opptak. Selv om vi har en lydfil liggende, betyr det ikke at vi har rett til å klone stemmen i den.

### 3.6 Gated tilgang og praktiske fakta

- `gated: false` — ingen klikk-vegg.
- Språk: **`no` er med** i språklisten (94 språk). Higgs TTS 3 er en av få modeller som både kan norsk og har uttrykkskontroll (21 emosjonstokens, 9 `[sfx:*]` inkl. latter).
- Krediteringsplikt: **ingen** for privat bruk.

### 3.7 Forbudt vs. krever egen avtale — oppsummert for Higgs TTS 3

Dette er skillet oppgaven ba om, og det er viktig fordi de to kategoriene har helt ulik karakter:

| **FORBUDT — uansett hva vi gjør** (ikke mulig å kjøpe seg ut av) | **KREVER EGEN AVTALE** (mulig, men ikke aktuelt for oss) |
|---|---|
| Klone/etterligne en virkelig persons stemme uten samtykke (§IV(b)(ii)) | Hoste modellen som API/SaaS for andre (§II-A(c)(i)) |
| Bruke output til å true, trakassere, bedra, ærekrenke (§IV(b)(iii)) | Distribuere eller videreselge modellen eller derivater (§II-A(c)(ii)) |
| Seksuelt innhold med mindreårige (§IV(b)(iv)) | Embedde modellen i produkt/app **gjort tilgjengelig for tredjeparter** (§II-A(c)(iii)) |
| Politisk bedrag, robocalls, falske sitater fra offentlige personer (§IV(b)(v)) | Finjustere/distillere for videresalg (§II-A(c)(ii)) |
| Fjerne vannmerker/proveniens (§IV(b)(viii)) | Kommersiell bruk utenfor Creator Use Grant (§III) |
| Trene andre generative modeller på output (§IV(b)(i)) | |
| Saksøke Boson over eierskapet (§IV(b)(x)) | |

**Poenget for familien:** Ingenting i høyre kolonne er noe vi planlegger. Det er bare venstre kolonne som gir oss reelle plikter, og den handler nesten utelukkende om **hvilke stemmer vi kloner og hva vi bruker lyden til**.

---

## 4. Boson Higgs TTS 2 — `bosonai/higgs-tts-2-3b-base`

**Lisens:** Boson Higgs Audio 2 Community License Agreement, utgivelsesdato 20. juni 2025.
**Kilde:** https://huggingface.co/bosonai/higgs-tts-2-3b-base/raw/main/LICENSE

### 4.1 En korreksjon til tidligere rapport

`01-tts-landskap.md` lister Higgs TTS 2 som «Non-commercial ("other")». **Det er ikke riktig.** Lisensen er en Meta Llama 3-avledet community-lisens, og den inneholder **ingen ikke-kommersiell begrensning i det hele tatt**:

> **§1(a):** «You are granted a non-exclusive, worldwide, non-transferable and royalty-free limited license under Boson's intellectual property or other rights owned by Boson embodied in the Higgs Materials **to use, reproduce, distribute, copy, create derivative works of, and make modifications to** the Higgs Materials.»

Ingen «Non-Commercial Purpose», ingen «research only», ingen omsetningsterskel. Den eneste kommersielle terskelen er:

> **§2, Additional Commercial Terms:** «If the annual active users of the products or services made available by or for Licensee … is greater than **100,000 annual active users** in the preceding calendar year, you must request an expanded license from Boson AI…»

For en husstand er 100 000 brukere irrelevant. **Higgs TTS 2 er lisensmessig den klart mest permissive av de fire undersøkte modellene** — mer permissiv enn Fish Drama 3, fordi den ikke har noen NC-sone i det hele tatt.

> **§1(b)(i):** «If you distribute or make available the Higgs Materials (or any derivative works thereof), or a product or service that uses any of them, including another AI model, you shall (A) provide a copy of this Agreement … and (B) prominently display "Built with Higgs Materials licensed from Boson AI USA, Inc., …"»

Igjen: attribusjon bare ved distribusjon.

### 4.2 To forbehold

**Forbehold 1 — Meta Llama 3 er skjøtet inn.** Lisensen sier i innledningen at den «is based upon the Meta Llama 3 Community License Agreement» og at «The terms and conditions of the Meta License Agreement are hereby incorporated herein by reference». I tillegg:

> **§1(b)(iv):** «Your use of the Higgs Materials must comply with applicable laws and regulations (including trade compliance laws and regulations) and adhere to the **Acceptable Use Policy for the Llama Materials (available at https://llama.meta.com/llama3/use-policy), which is hereby incorporated by reference** into this Agreement.»

Jeg forsøkte å hente denne policyen; `https://www.llama.com/llama3/use-policy/` omdirigerer nå til `developer.meta.com`, som jeg ikke fikk hentet. **Jeg har derfor ikke lest Llama 3-brukspolicyen i sin nåværende form** (`UBEKREFTET`). Det betyr at jeg ikke kan si presist hvilke enkeltforbud den pålegger oss. Det er sannsynlig at den forbyr impersonation og ulovlig bruk, men jeg bygger ikke rapporten på det.

**Forbehold 2 — modellen kan ikke norsk.** Språklisten er `en, zh, de, ko`. Det står ingenting om norsk. For en norsk familieassistent er dette i praksis diskvalifiserende, uansett hvor god lisensen er.

### 4.3 Hva dette betyr for valget

Higgs TTS 2 illustrerer en viktig ting: **den beste lisensen sitter på den modellen vi ikke kan bruke.** Higgs TTS 3 har norsk og uttrykkskontroll, men er research/non-commercial. Higgs TTS 2 er nesten helt fri, men er engelsk/kinesisk/tysk/koreansk. Familien må velge mellom lisenskomfort og språk.

---

## 5. NbAiLab sin norsk-finjusterte VoxCPM2 — finnes den?

**Kort svar: NEI. Modellen finnes ikke offentlig.**

### 5.1 Hva jeg sjekket, og hva jeg fikk

| Sjekk | URL | Resultat |
|---|---|---|
| Repoet direkte | `https://huggingface.co/api/models/NbAiLab/nb-tts-voxcpm2-voices-2607` | **HTTP 401** — `{"error":"Invalid username or password."}` |
| NbAiLab + «voxcpm» | `https://huggingface.co/api/models?author=NbAiLab&search=voxcpm` | **`[]`** — tomt |
| NbAiLab + «tts» | `https://huggingface.co/api/models?author=NbAiLab&search=tts&limit=100` | **1 treff:** `NbAiLab/salmon-f5-tts-north-sami` |
| Globalt «voxcpm» + språkfilter `no` | `https://huggingface.co/api/models?search=voxcpm&filter=no&limit=50` | Kun kloner/kvantiserte kopier av `openbmb/VoxCPM2` + kambodsjansk/mos-finetuning. **Ingen norsk finjustering.** |

**Om 401:** Hugging Face svarer 401 og ikke 404 når et repo ikke er offentlig tilgjengelig — det gjelder både ikke-eksisterende repoer og private repoer, fordi tjenesten ikke vil avsløre at et privat repo finnes. Jeg kan derfor ikke skille «finnes ikke» fra «finnes, men er privat». **Det jeg med sikkerhet kan si, er at repoet ikke er offentlig tilgjengelig i dag.** Kombinert med at NbAiLab-søket er helt tomt for voxcpm, er den praktiske konklusjonen at det ikke er publisert noe offentlig.

**Om navnet:** «2607» ser ut som en dato på formatet YYMM = juli 2026. Det er en plausibel navnekonvensjon for en utgivelse som ikke har skjedd ennå, eller som har skjedd internt. Jeg finner ingen spor av den. **Vi bør ikke planlegge rundt denne modellen.**

### 5.2 Hva NbAiLab faktisk har publisert av norsk tale

| Modell | Lisens | Språk | Gated | Merknad |
|---|---|---|---|---|
| **`NbAiLab/salmon-f5-tts-north-sami`** | **CC-BY-NC-4.0** | **Nordsamisk** (ikke bokmål) | Nei (`gated: false`) | Eneste TTS-modell under NbAiLab. 45,8 GB med sjekkpunkter (`model_last.safetensors` m.fl.), `diffusers`. Sist endret 2024-12-05. |
| **`versae/nb-nst-tts`** | **Apache-2.0** | Norsk (`no`, `nb`) | Nei | **Ikke NbAiLab** — utgitt av brukeren `versae`. SpeechT5-arkitektur, 2023. Fri lisens, men gammel og svak kvalitet sammenlignet med 2026-modellene. |
| **`SyntaxBreakers/Norsk_TTS`** | **Apache-2.0** | Norsk (`no`) | Nei | Ikke NbAiLab, men finjustert på **`NbAiLab/norwegian_parliament`**-datasettet. F5-TTS-basert (`SWivid/F5-TTS`), mars 2025. Fri lisens. |
| **`NbAiLab/nb-whisper*`** | ikke sjekket her | Norsk | — | **ASR, ikke TTS.** Kan ikke generere tale, og er derfor ikke en kandidat uansett lisens. Nevnes bare fordi den ofte blandes inn i TTS-diskusjoner. |

**Konklusjon for oppgave 3:** NbAiLab har **ikke** publisert en norsk bokmåls-TTS av nyere dato. Det nærmeste man kommer norsk tale med fri lisens er `versae/nb-nst-tts` (Apache-2.0, 2023) og `SyntaxBreakers/Norsk_TTS` (Apache-2.0, 2025) — begge utenfor NbAiLab. Nordsamisk er dekket av NbAiLab, men det er et annet språk.

### 5.3 VoxCPM2 i community — finnes norsk finjustering?

`openbmb/VoxCPM2` selv er **Apache-2.0** og fører `no` i språklisten. Det er den beste kombinasjonen av fri lisens og norsk støtte vi har funnet.

Jeg gikk gjennom alle treff på «voxcpm» (100 treff, pluss et filtrert søk på språk `no`). Finjusteringene jeg fant er: persisk, indic (hindi m.fl.), nepalsk, kambodsjansk, kasakhisk, russisk, vietnamesisk, punjabi, spansk, indonesisk, japansk og koreansk. **Ingen norsk.** Det som finnes av «norske» VoxCPM2-repoer er utelukkende kopier eller kvantiseringer av grunnmodellen (GGUF/MLX/ONNX), som arver `no`-taggen fra `openbmb/VoxCPM2` uten å være finjustert.

*Forbehold:* HF-søket er kappet ved 100 treff, så jeg kan ikke utelukke at en norsk finjustering ligger utenfor topp 100. Det språkfiltrerte søket (`filter=no`) er imidlertid en bredere sjekk, og der dukket det ikke opp noe norsk.

**Praktisk betydning for Nimay:** Vi må bruke VoxCPM2s innebygde norske støtte, eventuelt med voice design / referanseaudio for norsk aksent. Det finnes ingen ferdig norsk VoxCPM2 å hente.

### 5.4 `akhbar/chatterbox-tts-norwegian` — reell? Hva sier lisensen?

**Ja, den er reell.** HTTP 200, `private: false`, `gated: false`, 594 nedlastinger, 11 likes, sist endret 2025-08-06. Basismodell: `ResembleAI/chatterbox`. Språk: `no`, `nb`, `nn`.

Lisensfeltet i metadata sier `license_name: "commercial-license-agreement"`. **Men det er ikke det som står i lisensfilen.** Filen `LICENSE` inneholder:

> **`NonCommercial-Personal-Educational 1.0.0`**

Det er altså en **ikke-kommersiell** lisens, ikke en kommersiell avtale. Nok en gang: metadata-etiketten lyver, filen gjelder.

**Hva lisensen sier om vårt bruk — og her er den faktisk veldig god:**

> **§1, «Personal Use»:** «Use of the Model for **your own private, non‑commercial activities** (e.g., experimenting at home, personal projects).»

> **§2(a):** «**Run** the Model for your own Personal Use or within an Educational Use setting.»

> **§2(b):** «**Modify** the Model's source code or weights **solely** for your own Personal or Educational Use.»

Dette er en av de mest presise beskrivelsene av privat familiebruk vi har sett: «experimenting at home, personal projects». **Svaret er JA, uttrykkelig tillatt.**

**Restriksjoner:**

> **§3(a):** «**Redistribute, sublicense, upload, publish or otherwise make the Model or any derivative works available to any third party.**»

> **§3(b):** «Use the Model, or any derivatives, for any commercial purposes (including internal commercial use, offering services or products to third parties, or any use intended for monetary compensation or business advantage).»

Merk at §3(a) forbyr å gjøre modellen tilgjengelig for tredjepart — men sier ingenting om at *output* ikke kan brukes fritt. For familien er det greit.

**To røde flagg ved denne modellen:**

1. **Den inneholder referanseopptak av navngitte virkelige personer.** Repoet har filer som `Arnulf Overland - 05_05_04 - Female.wav`, `Arnulf Overland - 08_05_07 - Male.wav` osv. — disse er betingelseslyd for stemmekloning. Lisensen gir **ingen** rettigheter til disse stemmene. Å bruke dem til å klone «Arnulf Øverland»-stemmen er en **selvstendig rettslig risiko** (norsk åndsverk-/personvernrett), uavhengig av modelllisensen. Dette er samme problemstilling som Higgs §IV(b) «No Third-Party Rights Granted».
2. **Lisensen er amatørmessig utformet.** §8 sier: «This License is governed by the laws of **[Your Jurisdiction]**» — en uutfylt plassholder. Det gjør jurisdiksjonsspørsmålet uklart. Det gjør ikke tillatelsen mindre klar, men det forteller at lisensen ikke er gjennomgått av advokat.

### 5.5 Oppsummering av oppgave 3

| Påstand | Status |
|---|---|
| `NbAiLab/nb-tts-voxcpm2-voices-2607` finnes | **NEI** — 401, ikke offentlig |
| NbAiLab har en norsk VoxCPM2 | **NEI** — ingen voxcpm-repoer i det hele tatt |
| NbAiLab har norsk TTS | **NEI** for bokmål. Kun nordsamisk (`salmon-f5-tts-north-sami`, CC-BY-NC-4.0) |
| Norsk VoxCPM2 finjustering i community | **Ikke funnet** |
| `openbmb/VoxCPM2` støtter norsk | **JA** — `no` i språklisten, Apache-2.0 |
| `akhbar/chatterbox-tts-norwegian` er reell | **JA** — men lisensen er `NonCommercial-Personal-Educational 1.0.0`, ikke «commercial» |

---

## 6. Risikotabell for familien

| Modell | Lisens | Privat familiebruk tillatt? | Vilkår vi må oppfylle | Risiko | Anbefaling |
|---|---|---|---|---|---|
| **`openbmb/VoxCPM2`** | **Apache-2.0** | **JA** | Ingen. Behold lisensfilen hvis vi videreselger/endrer. | **Svært lav.** Standard åpen lisens, ingen NC-sone, ingen AUP-skjulte forpliktelser. | **Bruk** |
| **`fishaudio/drama-3`** | **Fish Audio Community License v1.0** | **JA** — uttrykkelig, og §III(c) nevner «an assistant's spoken replies» | (1) Ikke klon en identifiserbar persons stemme uten samtykke (§IV(b)(i)); (2) ikke fjern vannmerker (§IV(b)(iv)); (3) ikke tren andre tale-/grunnmodeller på output; (4) hvis vi slipper tredjeparter til: bind dem til tilsvarende vilkår | **Lav.** Tydeligst formulert for vårt bruk. Men 35 mrd MoE / ~35 GB — passer ikke på 12/16 GB VRAM | **Bruk med forbehold** (lisensmessig anbefalt; maskinvaren er hinderet) |
| **`fishaudio/s2-pro`** | **Fish Audio Research License** | **JA** — «personal use (i.e., hobbyist)» | (1) Ikke-kommersielt **kun** (avkrysningen sier «ONLY»); (2) ukjente plikter i Acceptable Use Policy som vi **ikke har fått lest** (404); (3) ikke tren andre grunnmodeller på output | **Middels.** Ikke fordi privat bruk er forbudt — det er det ikke — men fordi lisensen inkorporerer et dokument vi ikke kan lese, og fordi den ikke selv nevner impersonation | **Bruk med forbehold** (kun hvis vi kan leve med at AUP er ulest og at vi er låst til ikke-kommersielt) |
| **`bosonai/higgs-tts-3-4b`** | **Boson Higgs TTS 3 Research & Non-Commercial** | **JA** — «personal use (i.e., hobbyist projects)» | (1) KUN research/non-commercial (§II); (2) ikke klon virkelige personer uten «explicit, verifiable consent» (§IV(b)(ii)); (3) ikke fjern vannmerker (§IV(b)(viii)); (4) ikke tren andre modeller på output (§IV(b)(i)); (5) hvis lyden deles offentlig: vurder merkeplikt (§IV(b)(vii)); (6) ikke embed i app «made available to third parties» (§II-A(c)(iii)) | **Middels.** Klare, strenge regler, men formuleringen «third parties» er ikke definert for en familie (se 3.4). Ingen krediteringsplikt i praksis | **Bruk med forbehold** — best norsk + emosjon, men ikke-kommersielt forbehold må respekteres |
| **`bosonai/higgs-tts-2-3b-base`** | **Boson Higgs Audio 2 Community (Llama 3-avledet)** | **JA** | (1) Meta Llama 3 AUP gjelder (**ULEST** — se 4.2); (2) attribusjon kun ved distribusjon; (3) >100 000 brukere krever egen avtale | **Lav** lisensmessig, **men modellen kan ikke norsk** (`en, zh, de, ko`) | **Ikke bruk** — ikke på grunn av lisensen, men på grunn av språket |
| **`akhbar/chatterbox-tts-norwegian`** | **NonCommercial-Personal-Educational 1.0.0** | **JA** — «your own private, non‑commercial activities (e.g., experimenting at home)» | (1) Ikke redistribuer modellen eller derivater (§3(a)); (2) ikke kommersielt (§3(b)); (3) **ikke bruk de medfølgende referanseopptakene av navngitte personer som om vi hadde rett til stemmene** | **Middels.** Lisensen er grei for oss, men (a) medfølgende stemmeklipp av virkelige personer er en egen risiko, (b) §8 har uutfylt jurisdiksjonsplassholder, (c) metadata sier feil lisensnavn | **Bruk med forbehold** — aldri klon stemmene i repoet |
| **`NbAiLab/salmon-f5-tts-north-sami`** | **CC-BY-NC-4.0** | **JA** (ikke-kommersiell bruk er tillatt under CC-BY-NC) | Attribution (BY), ingen kommersiell bruk (NC) | **Lav** — men modellen er **nordsamisk**, ikke norsk bokmål | **Ikke bruk** (feil språk) |
| **`versae/nb-nst-tts`** | **Apache-2.0** | **JA** | Ingen | **Lav** lisensrisiko, **høy** kvalitetsrisiko (SpeechT5 fra 2023) | **Bruk med forbehold** — som fallback |
| **`SyntaxBreakers/Norsk_TTS`** | **Apache-2.0** | **JA** | Ingen | **Lav** lisensrisiko. F5-TTS på Stortinget-datasett; ukjent kvalitet for assistentbruk | **Bruk med forbehold** — verdt å teste |
| **`NbAiLab/nb-tts-voxcpm2-voices-2607`** | — | **Kan ikke vurderes** | — | **Finnes ikke offentlig** (HTTP 401) | **Ikke bruk** (eksisterer ikke) |

**Fargekode i praksis:** Bare `openbmb/VoxCPM2` er «grønn» — fri lisens, norsk, ingen skjulte forpliktelser. Drama 3 har den mest presise lisensen for vårt bruk, men er for stor for maskinvaren. Higgs TTS 3 er det beste kompromisset mellom norsk kvalitet og lisensklarhet, mot at vi aksepterer at modellen er ikke-kommersiell.

---

## 7. Tvil og uklarheter — samlet

Dette er de punktene hvor jeg **ikke** kan gi et sikkert svar, og hva tvilen består i. Jeg gjengir dem heller enn å skjule dem.

**7.1 Fish Audio Acceptable Use Policy er ulest.** FARL §IV(b) inkorporerer den «by reference», men lisensen oppgir ingen URL, og `fish.audio/terms/acceptable-use/` svarer 404. Konsekvens: for S2 Pro vet vi ikke om det finnes merkekrav eller impersonation-forbud utover det som står i lisensen. **Drama 3 rammes ikke av dette** — FACL har restriksjonene skrevet inn i selve teksten og nevner ingen AUP.

**7.2 Llama 3-brukspolicyen er ulest.** Higgs TTS 2 §1(b)(iv) inkorporerer `https://llama.meta.com/llama3/use-policy`, som nå omdirigerer til `developer.meta.com`. Jeg fikk ikke hentet innholdet. Konsekvens: ukjente enkeltforbud for Higgs TTS 2. (Mindre viktig fordi modellen ikke kan norsk.)

**7.3 Boson AUP er ulest.** Higgs TTS 3 §IV(b) og §V inkorporerer `https://boson.ai/acceptable-use`. Både `boson.ai/acceptable-use` og `boson.ai/terms/acceptable-use` svarer **404** i mine forsøk. Dette er påfallende: lisensen sier at AUPlan er en del av avtalen, men dokumentet er ikke å finne på den oppgitte adressen. **Konsekvens:** Higgs TTS 3 kan pålegge oss plikter vi ikke kjenner. Tvilen er reell, men begrenset — lisensen har allerede skrevet de viktigste restriksjonene (kloning, merking, vannmerker) inn i §IV(b) selv.

**7.4 «Third parties» i Higgs TTS 3 §II-A(c)(iii).** Se pkt. 3.4. Tvilen: er ektefelle/barn «tredjeparter»? Naturlig lesning sier nei; en formalistisk lesning sier ja. Jeg heller sterkt mot at husstanden er «You», men kan ikke bevise det.

**7.5 «or a product or service that uses any portion of them» i FARL §IV(a).** Setningen kan leses som at attribusjonsplikten utløses av å *ha* et produkt som bruker modellen — ikke bare av å distribuere. Hvis Nimay er «a product or service», kan «Built with Fish Audio» bli påkrevd selv uten distribusjon. Jeg mener dette er feillesning (leddet henger grammatisk sammen med «If You distribute or make available … to a third party»), men setningen er uklart formulert. **Merk at Drama 3 har samme konstruksjon, og der er den mindre problematisk fordi §III(c) uttrykkelig definerer assistentsvar som noe som *ikke* er en tjeneste for tredjepart.**

**7.6 Metadata-etiketter stemmer ikke med lisensfilene.** Tre tilfeller: Drama 3 (sier «research-license», filen er FACL v1.0), `akhbar/chatterbox-tts-norwegian` (sier «commercial-license-agreement», filen er NonCommercial-Personal-Educational), og Higgs TTS 2 (sies å være non-commercial i vår egen tidligere rapport, filen er en Llama 3-community-lisens). **Regel: les alltid filen, aldri `license_name`-feltet.**

**7.7 Gated-status er ikke det samme som avtalevilkår.** S2 Pro har `gated: false` (ingen teknisk sperre) men erklærer likevel en avkrysning i model card-metadataene. Man kan altså laste ned uten å akseptere noe — men lisensen sier at bruk i seg selv er aksept: «By clicking "I Accept" or **by using, distributing, or accessing** any portion or element of the Fish Audio Materials … You agree…». **Vi er bundet uansett.**

**7.8 Norsk lov gjelder i tillegg.** Alle fire lisenser er styrt av amerikansk rett (California) og sier at norsk/EU-rett ikke er avtalt. Det betyr at **lisensene ikke overstyrer norsk åndsverklov eller personvernforordningen**. Å klone en norsk persons stemme kan være ulovlig etter norsk rett selv om lisensen skulle tillate det — og omvendt kan norsk rett gi oss rettigheter lisensen ikke nevner (f.eks. uttak av output). **Dette er utenfor denne rapportens mandat, men det er den viktigste ikke-juridiske påminnelsen: en modelllisens er et gulv, ikke et tak, for hva som er lovlig.**

---

## 8. Konkrete rutiner for husstanden

Basert på det som faktisk står i lisensene — ikke generelle råd:

1. **Klon bare stemmer husstanden eier selv.** Dette er det eneste forbudet som er identisk i Drama 3 (§IV(b)(i)), Higgs TTS 3 (§IV(b)(ii)) og som ligger i veiledningen til alle. Samtykke fra den det gjelder, skriftlig notert, er nok internt.
2. **Ikke fjern eller svekk vannmerker.** Drama 3 §IV(b)(iv) og Higgs §IV(b)(viii). Vanlig redigering, komprimering og formatkonvertering er uttrykkelig lov (Drama 3 sier det rett ut).
3. **Ikke bruk generert tale til å trene en ny modell.** Fish §IV(b) og Higgs §IV(b)(i). Dette rammer eventuelle planer om å finjustere en egen Nimay-stemme på modellens egen output.
4. **Ikke gjør assistenten tilgjengelig for folk utenfor husstanden uten å tenke etter.** Drama 3 §IV(b) krever at tredjeparter bindes til tilsvarende vilkår; Higgs §II-A(c)(iii) krever egen avtale for apper «made available to third parties». En nabo som «bare skal prøve» er en tredjepart.
5. **Hvis lyden forlater huset, merk den.** Higgs §IV(b)(vii) krever tydelig merking av offentlig syntetisk lyd der loven krever det eller noen kan bli villedet. For lyd som bare spilles av hjemme: ikke nødvendig.
6. **Ta vare på lisensfilene.** Legg `LICENSE` fra hver modell i `research/model-cards/` eller ved siden av vektene. Hvis vi en dag deler noe — også internt i en README — er det disse filene som skal følge med (§IV(a) i alle fire lisenser).
7. **Skriv ned hvilke modeller som er ikke-kommersielle.** Fish S2 Pro, Higgs TTS 3 og `akhbar/chatterbox-tts-norwegian` er ikke-kommersielle. Skulle Nimay noen gang bli noe mer enn en familieassistent, må de byttes ut eller lisensieres på nytt. `openbmb/VoxCPM2` (Apache-2.0) er den eneste som uten videre tåler en slik overgang.

---

## 9. Kilder

Alle hentet 28. november 2026.

**Lisensfiler (primærkilder, lest i sin helhet):**
- Fish Audio S2 Pro — Fish Audio Research License Agreement: https://huggingface.co/fishaudio/s2-pro/raw/main/LICENSE.md
- Fish Audio Drama 3 — Fish Audio Community License v1.0: https://huggingface.co/fishaudio/drama-3/raw/main/LICENSE
- Boson Higgs TTS 3 — Research and Non-Commercial License: https://huggingface.co/bosonai/higgs-tts-3-4b/raw/main/LICENSE
- Boson Higgs TTS 2 — Boson Higgs Audio 2 Community License: https://huggingface.co/bosonai/higgs-tts-2-3b-base/raw/main/LICENSE
- `akhbar/chatterbox-tts-norwegian` — NonCommercial-Personal-Educational 1.0.0: https://huggingface.co/akhbar/chatterbox-tts-norwegian/raw/main/LICENSE

**Modellmetadata (HF-API):**
- https://huggingface.co/api/models/fishaudio/s2-pro (`gated: false`, `extra_gated_fields`)
- https://huggingface.co/api/models/fishaudio/drama-3 (`gated: false`, `cardData.license_name`)
- https://huggingface.co/api/models/bosonai/higgs-tts-3-4b (`gated: false`, språk inkl. `no`)
- https://huggingface.co/api/models/bosonai/higgs-tts-2-3b-base (`gated: false`, `en/zh/de/ko`)
- https://huggingface.co/api/models/akhbar/chatterbox-tts-norwegian
- https://huggingface.co/api/models/NbAiLab/salmon-f5-tts-north-sami
- https://huggingface.co/api/models/NbAiLab/nb-tts-voxcpm2-voices-2607 → **HTTP 401**

**Søk (verifisering av at noe ikke finnes):**
- https://huggingface.co/api/models?author=NbAiLab&search=voxcpm → `[]`
- https://huggingface.co/api/models?author=NbAiLab&search=tts&limit=100 → 1 treff
- https://huggingface.co/api/models?search=voxcpm&limit=100 → 100 treff, ingen norsk finjustering
- https://huggingface.co/api/models?search=voxcpm&filter=no&limit=50 → kun kopier av grunnmodellen
- https://huggingface.co/api/models?search=nb-tts&limit=100 → `versae/nb-nst-tts`, `NbAiLab/salmon-f5-tts-north-sami`
- https://huggingface.co/api/models?search=norsk&limit=50 → `SyntaxBreakers/Norsk_TTS` (Apache-2.0)

**Ikke tilgjengelig (dokumentert som hull):**
- `https://fish.audio/terms/acceptable-use/` → **404** (inkorporert i FARL §IV(b))
- `https://boson.ai/acceptable-use` og `https://www.boson.ai/terms/acceptable-use` → **404** (inkorporert i Higgs TTS 3 §IV(b))
- `https://llama.meta.com/llama3/use-policy` → omdirigerer til `developer.meta.com`, ikke hentet (inkorporert i Higgs TTS 2 §1(b)(iv))
- `https://huggingface.co/fishaudio/drama-3/raw/main/LICENSE.md` → **404** (lisensen heter `LICENSE`)
