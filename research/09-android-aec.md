# 09 — Ekko-kansellering på Android (AEC)

**Dato:** 29. november 2026
**Status:** Research + anbefaling. Ingen egen DSP-kode er skrevet.
**Gjelder:** Nimay fase 2 — talemodus med ekte munnlig avbrytelse (barge-in).

---

## 0. Kort svar

1. **Bruk plattformens AEC først.** `AudioRecord` med `VOICE_COMMUNICATION` +
   `AudioMode.MODE_IN_COMMUNICATION` + eksplisitt `AcousticEchoCanceler` er den eneste
   løsningen som koster 0 byte, 0 ms og 0 lisensarbeid. Den er allerede koblet inn i
   `android/app/src/main/java/no/nimay/app/audio/MicEngine.kt`.
2. **Ikke stol på den.** Android krever ikke at enheten har AEC, bare at den *som har det*
   eksponerer det gjennom `AcousticEchoCanceler` (CDD/Android 10: «SHOULD provide AEC for
   `VOICE_COMMUNICATION`»). `isAvailable()` er falsk på en god del enheter, og API-et har
   ingen tuning — bare av/på.
3. **Mål på ekte telefon før dere bestemmer.** Emulatoren har ingen akustisk vei og kan
   ikke svare på om AEC-en faktisk fjerner Nimays egen stemme.
4. **Hvis plattform-AEC-en feiler: WebRTC AEC3.** Moden, BSD-3, brukt av Jitsi, LiveKit,
   Chromium og PulseAudio. Realistisk i en Compose-app via NDK/JNI, men det koster
   ~1–3 MB per ABI, 20–60 ms ekstra latens og en JNI-bro. Det er fase 3-arbeid, ikke fase 2.

---

## 1. Problemet Nimay faktisk har

Talemodus spiller Nimays TTS ut på høyttaleren mens mikrofonen er åpen, fordi brukeren skal
kunne avbryte midt i en setning. Da går det som følger:

```
TTS (høyttaler) ──► rommet ──► mikrofon ──► VAD/ASR
        │                                        ▲
        └──────── direkte akustisk lekkasje ─────┘
```

Uten kansellering hører VAD-en Nimays egen stemme som «brukeren snakker» og avbryter
assistenten. Dette er den vanligste feilmodusen i hjemmelagde taleassistenter, og den er
newnt som hovedrisiko i `research/02-s2s-og-sanntid.md` §«Ekkokansellering (AEC)».

AEC løser det ved å bruke **det som spilles av** (far-end / render) som referanse og trekke
den estimerte akustiske veien fra mikrofonsignalet (near-end / capture). Kvaliteten måles
typisk som **ERLE** (echo return loss enhancement, dB) og som hvor mye brukerens tale beholdes
under **double-talk**.

To ting gjør dette vanskelig på Android:

- **Referansen er ikke alltid kjent for appen.** Plattformens AEC bruker enhetsmikseren som
  referanse. Spiller du TTS på `USAGE_MEDIA` mens mikrofonen kjører `VOICE_COMMUNICATION`, er
  det ikke sikkert at utgangen inngår i referansen slik du tror. Ruting (høyttaler, earpiece,
  Bluetooth, USB) endrer den akustiske veien og dermed AEC-en.
- **Halv-dupleks er alltid et fallback.** Å dempe eller stoppe TTS-en når brukeren begynner å
  snakke gir ingen ekko-fjernelse, men det gir en forutsigbar opplevelse. Det er billig og bør
  være sikkerhetsnettet, ikke hovedløsningen.

---

## 2. Androids innebygde `AcousticEchoCanceler`

### 2.1 Hva det er

| Egenskap | Verdi |
|---|---|
| Klasse | `android.media.audiofx.AcousticEchoCanceler` (arv fra `AudioEffect`) |
| API-nivå | **16** (Android 4.1) |
| Festes til | én `AudioRecord`-sesjon (`record.audioSessionId`) — ikke til en output-miks |
| Styring | `create(sessionId)`, `enabled = true/false`, `release()`. **Ingen parametere.** |
| Kilder | Fungerer i praksis med `VOICE_COMMUNICATION` (og delvis `VOICE_RECOGNITION`); ikke med `MIC`/`CAMCORDER` |
| Krever | `RECORD_AUDIO`; `MODIFY_AUDIO_SETTINGS` for lyd-effekter generelt |
| Typisk kombinasjon | `AudioManager.MODE_IN_COMMUNICATION` + `VOICE_COMMUNICATION` + `AcousticEchoCanceler` + `NoiseSuppressor` (+ ev. `AutomaticGainControl`) |

Koden er liten og ligger i `MicEngine.kt`:

```kotlin
val rec = AudioRecord.Builder()
    .setAudioSource(MediaRecorder.AudioSource.VOICE_COMMUNICATION)
    .setAudioFormat(/* 16 kHz, mono, PCM16 */)
    .build()

if (AcousticEchoCanceler.isAvailable()) {
    AcousticEchoCanceler.create(rec.audioSessionId)?.enabled = true
}
```

Appen rapporterer `available` / `enabled` / `NS` tilbake til Innstillinger → Avansert, slik at
det som faktisk ble slått på er synlig — ikke bare det vi ba om.

### 2.2 Hva Android garanterer — og ikke garanterer

Android 10+ sin plattformdokumentasjon sier at enheter **bør** legge en AEC i opptaksveien for
`VOICE_COMMUNICATION`, og at **hvis** de gjør det, **må** den kunne oppdages og styres gjennom
`AcousticEchoCanceler` ([Configure preprocessing effects](https://source.android.com/docs/core/audio/implement-pre-processing)).
CDD formulerer det samme som «strongly recommended», ikke «must»
([Android 16 CDD](https://source.android.com/docs/compatibility/16/android-16-cdd)).

Konsekvensen er målbart fragmentert:

- `isAvailable()` kan returnere `false` på enheter som *har* en AEC, men bare for tale-anrop.
- Noen enheter har AEC som bare virker i earpiece, ikke på høyttaler.
- Noen AEC-er er aggressive og demper brukerens tale under double-talk (dårlig for avbrytelse).
- Noen er svake og etterlater hørbar TTS i mikrofonen (falsk barge-in).

Det finnes **ingen** offentlig API for å justere filterlengde, delay, aggressivitet eller
double-talk. `AcousticEchoCanceler` er i praksis en av/på-bryter til en svart boks levert av
OEM-en. Det er den viktigste grunnen til at WebRTC AEC3 finnes som alternativ.

### 2.3 AGC og NS

- `NoiseSuppressor` er nyttig, men kan fjerne pust og svake konsonanter. For ASR kan det gi
  dårligere transkripsjon. Slå på, mål WER, vurder av.
- `AutomaticGainControl` kan pumpe: når TTS-en starter, demper AGC-en alt, og når den stopper,
  øker den igjen. Det gir hørbar «pusting» og gjør VAD-terskler ustabile. **Ikke slå på AGC som
  standard** i en assistent som lytter kontinuerlig.
- `VOICE_COMMUNICATION` er tunet for samtale, ikke for ASR. Vil dere ha best mulig
  transkripsjon *uten* samtidig avspilling, er `VOICE_RECOGNITION` ofte bedre — men da mister
  dere AEC. De to målene står mot hverandre; velg per fase (lytter vs. snakker).

### 2.4 Emulatoren

Emulatoren kjører med `-no-audio` og har ingen akustisk vei mellom «høyttaler» og «mikrofon».
AEC-en kan rapportere `isAvailable() = false` eller være en no-op. **Ingen AEC-konklusjon kan
tas på emulator.** Det er derfor fase 2-appen viser AEC-status som diagnostikk, ikke som en
påstand om at ekko er borte.

---

## 3. WebRTC AEC3

### 3.1 Hva det er

AEC3 er WebRTCs tredje generasjons ekko-kansellerer, en del av **AudioProcessing**-modulen
(APM) i `libwebrtc`. Den bruker en adaptiv blokk-frekvensfilter-modell med delay-estimering,
transparent modus og double-talk-deteksjon. AEC3 ble standard i APM i Chromium 88, og
`webrtc-audio-processing` 2.0 er oppdatert til WebRTC M131 med AEC3 som standard
([NEWS](https://docs.rs/crate/webrtc-audio-processing-sys/latest/source/webrtc-audio-processing/NEWS)).

API-et er C++ og ser i grove trekk slik ut:

```cpp
auto apm = webrtc::AudioProcessingBuilder().Create();
apm->ApplyConfig(config);                       // AEC3, NS, AGC, VAD

// Hver 10 ms:
apm->ProcessReverseStream(farEndFrame);         // TTS som spilles av
apm->ProcessStream(nearEndFrame);               // mikrofon → renset signal
```

Nøkkelen er `ProcessReverseStream`: appen må selv mate inn **nøyaktig** det som går til
høyttaleren. Det er nettopp dette plattform-AEC-en skjuler for oss, og det er derfor AEC3 kan
fungere bedre: referansen er kjent, og delay kan estimeres.

### 3.2 Hvordan det brukes på Android

Tre realistiske veier, i stigendearbeidsmengde:

| Vei | Hva | Fordeler | Ulemper |
|---|---|---|---|
| **A. `webrtc-audio-processing` via NDK/JNI** | Bygg APM-biblioteket (meson) for `arm64-v8a`/`armeabi-v7a`, kall `ProcessStream`/`ProcessReverseStream` fra en JNI-bro | BSD-3, ingen libwebrtc-avhengighet, full AEC3-kontroll | Meson/NDK-verktøykjede, abseil, ~1–3 MB per ABI, JNI-kode |
| **B. Full `libwebrtc`** (Jitsi/LiveKit-bygg) | Dra inn `org.webrtc` og bruk `JavaAudioDeviceModule`/APM | Ferdig bygget, mye brukt | Stort (titalls MB), trekker inn nettverk/kodeker, lite fleksibelt API |
| **C. Ferdig AEC3-uttrekk** | F.eks. `kyralo/android-webrtc-aec3` eller KMP-bindingen `webrtc-aec3-kmp` (har Compose-demo) | Minst arbeid, bevist i Compose | Unge prosjekter, må vurderes for lisens/vedlikehold |

**Lisens:** BSD-3-Clause for `webrtc-audio-processing` og WebRTC-koden
([Debian copyright](https://tracker.debian.org/media/packages/w/webrtc-audio-processing/copyright-1.3-3)).
Det er kompatibelt med Nimays privatbruk og krever bare attribusjon.

**Størrelse:** kildekoden til `webrtc-audio-processing` 0.3 er ~5,7 MB
([Debian](https://sources.debian.org/src/webrtc-audio-processing/0.3-1/COPYING/)); en strippet
`.so` for én ABI ligger typisk i størrelsesorden 1–3 MB. **Mål selv** etter bygg — tallet
avhenger av hvilke deler av APM som tas med.

**Latens:** APM prosesserer 10 ms rammer. Selve AEC3 legger til lite (delay-estimering og
filteroppdatering), men i en Android-app kommer 20–60 ms ekstra fra JNI-bro, ringbuffere og
AudioTrack/AudioRecord. For Nimay er ikke det kritisk: avbrytelse måles fra tale til
avspilling stopper, ikke fra tale tilbake til brukeren.

**Realistisk i Compose?** Ja. AEC-en ligger under UI-laget, i `audio/`-pakken, og eksponeres
som et grensesnitt. `webrtc-aec3-kmp` har en Android-Compose-demo som gjør nettopp
mikrofon → AEC3 → høyttaler med bryter for AEC og delay-slider. Det er beviset på at
integrasjonen er gjennomførbar; det er ikke et bevis på at den er nødvendig.

### 3.3 Prosjekter som gjør dette i dag

| Prosjekt | Bruk |
|---|---|
| **Jitsi Meet** | libwebrtc; har egen `AudioDeviceManager` for å skru HW-AEC av/på per enhet ([commit](https://gitlab.isir.upmc.fr/fecc-visio/jitsi/jitsi-meet/-/commit/49e3b03885bd0c00fcd9b64c2f4d6b77ad68b62a?action=show&controller=projects%2fcommit&id=49e3b03885bd0c00fcd9b64c2f4d6b77ad68b62a&namespace_id=fecc-visio%2fjitsi&project_id=jitsi-meet&w=1)) |
| **LiveKit** | WebRTC-transport med AEC i klienten; anbefalt i `research/02` for barge-in |
| **Signal / Element Call** | libwebrtc i appen |
| **Chromium / Chrome** | AEC3 er standard i APM |
| **PulseAudio / PipeWire** | `module-echo-cancel` bruker `webrtc-audio-processing` |
| **kiosk-satellite** | byttet tilbake til WebRTC AEC3 som ekko-kansellerer ([commit](https://github.com/jxlarrea/kiosk-satellite/commit/8d87c2d5ea8fdfd59ba64173cc79b6038086f076)) |
| **webrtc-aec3-kmp** | KMP-binding med Compose-demo og ERLE/ERL-måling ([Klibs](https://klibs.io/project/Enaium/webrtc-aec3-kmp)) |

Mønsteret er tydelig: **de som trenger pålitelig full-dupleks bruker WebRTC, ikke
plattform-AEC-en.** Jitsi skrur til og med *av* OEM-AEC-en på enheter der den forstyrrer.

---

## 4. Hvordan ekte munnlig avbrytelse verifiseres

### 4.0 Hva Nimay allerede har målt (fase 1C, desktop)

`docs/02-RAPPORT-FASE-1C.md` rapporterer en **kalibrert demping** på 30 dB når assistenten
snakker, 0 falske avbrudd av 184 blokker, og **80 ms** fra brukeren begynner å snakke til
avspillingen stopper. Det er ikke adaptiv kansellering: dempingen er en fast kurve kalibrert
mot rommet, og testen er syntetisk (lineær romimpulsrespons, ingen klokkedrift eller
dobbelt-tale-konvergens). Rapporten sier det selv: «Ekte rom gir lavere demping», og
resultatene må reproduseres med fysisk høyttaler og mikrofon.

Det er likevel en viktig referanse: **80 ms er oppnåelig på Android uten AEC3**, fordi
avbrytelsen styres av VAD + avspillingskontroll, ikke av kanselleringen. AEC-en bestemmer
om VAD-en *tror* på brukeren, ikke hvor raskt `AudioTrack` kan stoppe.

Android-appen i fase 2 bruker `POST /api/speak` (ferdig WAV). Serveren har også
`POST /api/speak/stream` (rå s16le + `X-Sample-Rate`), som gir kortere tid til første lyd
og er det rette for avbrytelse under avspilling. Det er ikke koblet i appen ennå — se
`docs/android/STATUS.md` §4.1.

### 4.1 Oppsett

- Fysisk telefon (Moto G86 Power eller tilsvarende), **ikke emulator**.
- Telefonen på bordet, høyttaler på, mikrofonen åpen, TTS som spiller en kjent tekst.
- Ekstern opptak av begge signaler, eller `AudioPlaybackCapture` (API 29+) for utgangen
  kombinert med mikrofonopptak. Ideelt: et stereoopptak der venstre kanal er TTS-referansen
  og høyre er mikrofonen, slik at både ekko og avbrytelse kan måles i ettertid.
- Tre avstander (0,3 / 0,8 / 1,5 m), to volum (50 % / 100 %), 20 forsøk per kombinasjon.
- Test både med og uten AEC, og med/uten `MODE_IN_COMMUNICATION`.

### 4.2 Målinger

| Måling | Definisjon | Krav |
|---|---|---|
| **Barge-in-latens** | Tid fra VAD markerer taleonset til avspillingen er under −40 dBFS (eller `AudioTrack.pause()`) | **< 150 ms** (DESIGN.md §4.4) |
| **Falsk barge-in** | Andel TTS-avspillinger som avbrytes av seg selv uten at brukeren snakker | **< 5 %** |
| **ERLE** | `10·log10(P_ekko / P_rest)` målt uten double-talk | **≥ 15–20 dB** på 0,8 m |
| **Double-talk-bevaring** | WER på brukerens avbrytelsesfrase mens TTS spiller, sammenlignet med stille rom | **< +10 prosentpoeng** |
| **Opplevd stopp** | Video av skjermen + lyd; hvor mange frames etter talen flaten går til «lytter» | Skal samsvare med lyden, ikke bare UI |

Målingen bør ligge i et lite Python-script som leser stereofilen, finner taleonset med
energi/VAD, og finner første sample der TTS-kanalen faller under terskelen. Det er samme
metode som `docs/design/BEGRUNNELSE.md` §4.4 beskriver som «den viktigste enkeltmålingen i
hele talemodus».

### 4.3 Fallgruver

1. **Høyttalertilbakekobling og rommet.** AEC-en er trent på en bestemt høyttaler/mikrofon-
   avstand. På kjøkkenbenken med harde flater er etterklangen lengre, og AEC3 trenger lengre
   filter. Mål i det rommet appen faktisk brukes.
2. **Bluetooth.** Med BT-headset er mikrofonen og høyttaleren på samme enhet, men
   SCO/HFP-rutingen gir 8/16 kHz, 100–300 ms latens og en annen referanse. AEC-en på telefonen
   ser ikke nødvendigvis BT-utgangen. Test BT separat; ikke anta at telefonspeaker-resultatet
   gjelder.
3. **Halv-dupleks som «løsning».** Å mute mikrofonen mens Nimay snakker fjerner ekkoet, men
   gjør avbrytelse umulig — og det er nettopp avbrytelse som er poenget. Halv-dupleks er et
   sikkerhetsnett når AEC-en svikter, ikke standardoppførselen.
4. **AGC og volum.** Systemets medievolum, høyttalerbeskyttelse og AGC påvirker både ekkoet og
   terskelen. Lås volumet under målingen.
5. **Audiofokus og ruting.** Når Nimay tar `AUDIOFOCUS_GAIN_TRANSIENT_MAY_DUCK`, kan
   musikkmikseren endre seg og dermed referansen. Sjekk at TTS-en faktisk går til høyttaleren
   (`AudioManager.getCommunicationDevice()` / `isSpeakerphoneOn`).
6. **Emulatoren.** `-no-audio`, `swiftshader_indirect` og ingen akustisk vei. Den kan brukes
   til UI og til å se at AEC-status rapporteres, ikke til å måle ekko.
7. **Måling av UI, ikke lyd.** En skjerm som går til «lytter» 40 ms før lyden stopper ser bra
   ut på video, men er feil. Logg `AudioTrack`-posisjon og `playbackHeadPosition` sammen med
   UI-tilstanden.

---

## 5. Anbefaling til Nimay

### 5.1 Fase 2 (nå)

- **Bruk plattform-AEC-en**, slik `MicEngine.kt` gjør: `VOICE_COMMUNICATION` +
  `MODE_IN_COMMUNICATION` + `AcousticEchoCanceler` (og `NoiseSuppressor`, men **ikke**
  `AutomaticGainControl` som standard).
- **Vis ærlig status** i Innstillinger → Avansert: «På / Tilgjengelig / Ikke målt», kilde og
  om NS er på. Det er allerede koblet til `VoiceUiState.aec`.
- **Ha halv-dupleks som fallback:** hvis `aec.enabled == false`, demp TTS-en eller stopp
  avspillingen når VAD-en ser tale over en terskel. Det er bedre å avbryte for sent enn å
  avbryte seg selv.
- **Ikke bygg egen DSP.** Det er ikke et fase 2-arbeid, og det er ikke der Nimay vinner.

### 5.2 Fase 3 (hvis målingen på ekte telefon feiler)

Integrer **WebRTC AEC3 via `webrtc-audio-processing` 2.x** bak et `EchoCanceller`-grensesnitt:

```kotlin
interface EchoCanceller {
    fun processCapture(pcm: ShortArray): ShortArray
    fun processRender(pcm: ShortArray)   // TTS-bufferet, samme som spilles
    fun reset()
}
```

- Bygg for `arm64-v8a` (og `armeabi-v7a` hvis dere fortsatt støtter det), meson + NDK.
- Mat `processRender` med **nøyaktig** TTS-bufferet før det skrives til `AudioTrack`.
- Regn med 20–60 ms ekstra latens og 1–3 MB per ABI. Det er akseptabelt for en assistent som
  allerede venter på TTS.
- Lisens: BSD-3. Legg `COPYING` i `assets/licenses/` og nevn det i «Om Nimay».
- Alternativ hvis dere vil spare byggearbeid: `webrtc-aec3-kmp` (Compose-demo finnes), men
  vurder vedlikehold og lisens før dere binder dere.

### 5.3 Go/no-go før fase 3

Kjør målingen i §4 på Moto G86 Power. Gå videre til AEC3 **bare** hvis ett av disse er sant:

- `isAvailable() == false` på målenheten, **eller**
- ERLE < 10 dB på 0,8 m, **eller**
- falsk barge-in > 5 %, **eller**
- double-talk-bevaring faller mer enn 15 prosentpoeng.

Hvis plattform-AEC-en klarer målene, er AEC3 unødvendig kompleksitet i fase 3.

---

## 6. Kilder

- [Android: Configure preprocessing effects](https://source.android.com/docs/core/audio/implement-pre-processing)
- [Android 16 CDD](https://source.android.com/docs/compatibility/16/android-16-cdd)
- [AcousticEchoCanceler (API 16)](https://developer.android.com/reference/android/media/audiofx/AcousticEchoCanceler)
- [AudioEffect — sesjonsbaserte effekter](https://developer.android.com/reference/android/media/audiofx/AudioEffect)
- [webrtc-audio-processing NEWS (AEC3 som standard, 2.0 = M131)](https://docs.rs/crate/webrtc-audio-processing-sys/latest/source/webrtc-audio-processing/NEWS)
- [webrtc-audio-processing lisens (BSD-3)](https://tracker.debian.org/media/packages/w/webrtc-audio-processing/copyright-1.3-3)
- [webrtc-audio-processing kildekodestørrelse (Debian)](https://sources.debian.org/src/webrtc-audio-processing/0.3-1/COPYING/)
- [kyralo/android-webrtc-aec3](https://github.com/kyralo/android-webrtc-aec3)
- [webrtc-aec3-kmp (Compose-demo, ERLE/ERL)](https://klibs.io/project/Enaium/webrtc-aec3-kmp)
- [Jitsi: egen AudioDeviceManager for HW-AEC](https://gitlab.isir.upmc.fr/fecc-visio/jitsi/jitsi-meet/-/commit/49e3b03885bd0c00fcd9b64c2f4d6b77ad68b62a)
- [kiosk-satellite: tilbake til WebRTC AEC3](https://github.com/jxlarrea/kiosk-satellite/commit/8d87c2d5ea8fdfd59ba64173cc79b6038086f076)
