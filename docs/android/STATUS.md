# Nimay Android — status fase 2

**Dato:** 29. november 2026
**Bygget av:** Android-agenten (fase 2, oppgave A)
**Prosjekt:** `C:\Prosjekter\nimay-assistant\android\`
**APK:** `android/app/build/outputs/apk/debug/app-debug.apk` (27,3 MB, debug)

---

## 1. Kort oppsummering

- **Appen kompilerer.** `gradlew assembleDebug` er kjørt til `BUILD SUCCESSFUL`.
- **Appen kjører på emulatoren** (AVD `omp`, Android API 35, 1080×2340 @ 440 dpi).
- **Alle fire skjermer er tatt opp på emulatoren**, pluss talemodus i fem faser og to
  ærlige feil-/offlinetilstander. Se `docs/android-screens/`.
- **Ekte TTS er verifisert**: appen logger inn mot Voice Studio, henter 14 stemmer, ber om
  WAV og spiller den med `AudioTrack` mens nivået måles fra PCM-en. Skjermbildet
  «Snakker» viser ekte metadata: *5,72 s · 48000 Hz*.
- **AEC er ikke verifisert** — emulatoren har ingen akustisk vei. Den rapporterer
  `AcousticEchoCanceler.isAvailable() = false`, og appen viser «Ikke tilgjengelig».
- **ASR finnes ikke i fase 2.** Talemodus sender en fast demo-setning, og UI-et sier det.

---

## 2. Hva som er bygget

### 2.1 Teknisk oppsett

| Del | Valg |
|---|---|
| Språk | Kotlin 2.1.0 |
| UI | Jetpack Compose (BOM `2024.12.01`), Material 3 kun som grunnmur |
| Bygg | AGP 8.7.3, Gradle wrapper 8.11.1, JDK Temurin 21.0.13.1+2 |
| SDK | `minSdk 31`, `targetSdk 35`, `compileSdk 35` |
| Navigasjon | `navigation-compose` 2.8.5 |
| Nett | OkHttp 4.12.0 |
| Lyd | `AudioRecord` + `AudioTrack`, `AcousticEchoCanceler` |
| WebView | **Ingen** |
| Skrift | Fraunces, Schibsted Grotesk, JetBrains Mono (variable TTF-er i `res/font/`, OFL) |

`JAVA_HOME` peker på `C:\Prosjekter\nimay-assistant\.tools\jdk\jdk-21.0.13.1+2`.
JDK og Gradle ble installert lokalt fordi maskinen manglet begge.

### 2.2 Filer

```
android/
  settings.gradle.kts, build.gradle.kts, gradle.properties, local.properties
  gradlew / gradlew.bat / gradle/wrapper
  app/build.gradle.kts
  app/src/main/AndroidManifest.xml
  app/src/main/res/font/{fraunces,schibsted_grotesk,jetbrains_mono}.ttf
  app/src/main/assets/licenses/*-OFL.txt
  app/src/main/java/no/nimay/app/
    MainActivity.kt              edge-to-edge, tema, NavHost, bunnavigasjon
    data/NimayRepository.kt      grensesnitt: login, health, voices, speak
    data/HttpNimayRepository.kt  OkHttp-klient mot http://10.0.2.2:8088
    audio/MicEngine.kt           AudioRecord + RMS + AEC/NS
    audio/TtsPlayer.kt           AudioTrack-strømming + utnivå
    audio/WavDecoder.kt          RIFF/PCM16-leser
    voice/VoiceViewModel.kt      faser, mikrofon, TTS, innlogging, AEC-status
    ui/theme/{Tokens,Type,Theme}.kt
    ui/NimayIcons.kt             egne vektorikoner (ikke Material Symbols)
    ui/NimayHaptics.kt           tick/click/heavy/dobbel med 300 ms-tak
    ui/AppSettings.kt            SharedPreferences for de fire bryterne
    ui/components/{Common,PhaseVisual}.kt
    ui/screens/{Home,Voice,Chat,Settings}Screen.kt
```

### 2.3 Designimplementasjon

- **Theme.kt** har egne semantiske tokens fra `DESIGN.md` §4–§6. Mørk er primær; lys er
  utledet. `dynamicColor` er ikke brukt. Material-farger er overstyrt, ikke arvet.
- **Typografi** følger §3.2 med Fraunces/Schibsted Grotesk/JetBrains Mono og
  variabelaksene `SOFT 40` / `WONK 0` på Fraunces.
- **Talemodus** er én flate, `PhaseVisual`, som tegner amplitude-ring, fem lydbarer,
  roterende bue og brutt feilring. Amplituden kommer fra faktisk RMS (mikrofon eller
  TTS-PCM), ikke fra en animasjonsloop.
- **Faser** er en `sealed interface`, ikke en enum med flagg. Fasebytter skjer på
  hendelser: mikrofon åpnet, HTTP-svar mottatt, første PCM-buffer skrevet, avspilling
  ferdig. Se `VoiceViewModel.kt`.

---

## 3. Hva som er verifisert på emulatoren

| Ting | Status | Bevis |
|---|---|---|
| Bygg | ✅ | `BUILD SUCCESSFUL` etter fire runder med kompileringsfeil (se §5) |
| Installasjon | ✅ | `adb install -r`, `minSdk 31` på API 35 |
| Hjem | ✅ | `01-hjem.png` — daglinje, handleliste, taleknapp, bunnavigasjon |
| Samtaler | ✅ | `02-chat.png` — verktøykall, kilder, kodeblokk, composer |
| Innstillinger | ✅ | `03-innstillinger.png`, `04-innstillinger-avansert.png` |
| Navigasjon | ✅ | Bunnfaner, tilbake fra chat, kollaps av talemodus |
| Avkrysning i handleliste | ✅ | Toggle oppdaterer «1 av 5» og stryker teksten |
| Mikrofon | ✅ (åpner) | `RECORD_AUDIO` gitt med `pm grant`; `AudioRecord` starter, AEC-status rapporteres |
| AEC | ⚠️ utilgjengelig | Emulatoren svarer `isAvailable() = false`; vises som «Ikke tilgjengelig» |
| Innlogging | ✅ | Skjema i Innstillinger → Avansert; token fra `POST /api/login` (eier/admin) |
| Stemmeliste | ✅ | 14 stemmer fra `GET /api/voices` |
| TTS | ✅ | `POST /api/speak` → WAV → `AudioTrack`; skjermbilde viser 5,72 s / 48 kHz |
| Feiltilstand | ✅ | `09-talemodus-feil.png` — ekte «Ikke innlogget»-feil, brutt ring, ingen animasjon |
| Offline-modus | ✅ (simulert) | `10-talemodus-offline.png` — satt emulatorens HTTP-proxy til en død port, så health feilet |
| Haptikk | ⚠️ ikke testet | Krever fysisk enhet; emulatoren har ingen vibrator |
| Lyd inn/ut | ⚠️ ikke reelt | Emulatoren kjører med `-no-audio`; RMS er 0 ved lytting |

### 3.1 Skjermbilder

Alle ligger i `docs/android-screens/` og er tatt med
`adb shell screencap -p` + `adb pull` (ikke PowerShell-redirect, som korrumperer PNG).

| Fil | Skjerm/tilstand |
|---|---|
| `01-hjem.png` | Hjem, mørk modus, demodata |
| `02-chat.png` | Tekstchat med verktøykall, kilder og kodeblokk |
| `03-innstillinger.png` | Innstillinger, kategorier, Personlighet og stemme åpen |
| `04-innstillinger-avansert.png` | Avansert: Voice Studio tilkoblet, 14 stemmer, AEC «Ikke tilgjengelig» |
| `05-innlogging.png` | Innloggingsdialog mot Voice Studio |
| `06-talemodus-lytter.png` | Lytter, AEC-status, tom amplitude (ingen lyd i emulatoren) |
| `07-talemodus-tenker.png` | Tenker, roterende bue, ærlig ASR-notat |
| `08-talemodus-snakker.png` | Snakker, ekte TTS, amplitude fra PCM |
| `09-talemodus-feil.png` | Feilfase: ikke innlogget, brutt ring |
| `10-talemodus-offline.png` | Offline: bare en prikk, ingen ring, ingen bevegelse |

### 3.2 Viktig om skjermbildene

- Emulatoren er **393×850 dp** (1080×2340 @ 440 dpi), ikke 360×780 som mockupen.
  Layouten er den samme, men det er mer luft. På en ekte 360 dp-telefon må
  `display/m` og daglinjen kontrolleres på nytt.
- Skjermbildene er tatt på API 35 med **treknapps navigasjon**, ikke gestnavigasjon.
- Innloggingen ble utført mot det ekte API-et. For å automatisere skjermbildene ble
  tokenet skrevet til appens `SharedPreferences` med `run-as` (debug-bygg). Selve
  innloggingsskjemaet i appen er ekte og bruker `POST /api/login`; PIN-en lagres aldri.

---

## 4. Hva som gjenstår

### 4.1 Mangler i skjelettet

1. **ASR.** Talemodus har ingen transkripsjon. `stopListeningAndSpeak()` sender en fast
   demo-setning og sier det i UI-et. Neste steg er Whisper/Parakeet på enheten eller
   streaming-ASR over HTTP.
2. **Strømmende TTS.** Appen bruker `POST /api/speak` (ferdig WAV). Serveren har allerede
   `POST /api/speak/stream` (s16le + `X-Sample-Rate`). Det gir kortere tid til første lyd
   og er det rette for barge-in; `TtsPlayer` må da skrive underveis i stedet for etterpå.
3. **Ekte barge-in.** Ingen VAD, ingen avbrytelse mens Nimay snakker. AEC-en er koblet inn,
   men ikke målt. Se `research/09-android-aec.md` for testplan og anbefaling.
4. **Innholdet er demodata.** Kalender, vær, handleliste og chat er statiske. Ingenting
   lagres utenom de fire innstillingene.
5. **Ingen språkmodell.** Chatten svarer ærlig at språkmodellen ikke er koblet til.
6. **Enhetsisolering i UI.** API-et har roller (eier/partner/barn), men appen viser alle
   stemmer kontoen har tilgang til, uten profilbytte.
7. **Lys modus** er implementert i temaet, men ikke fotografert eller kontrasttestet.
8. **Tekstskalering 1,3/1,5/2,0** og TalkBack er ikke testet.
9. **Baseline profile**, app-ikon på alle tettheter og release-signering mangler.
10. **`AecStatus.measured`** skiller «ikke målt» fra «målt og utilgjengelig», men verdien
    nullstilles ved omstart fordi den bare lever i ViewModel.

### 4.2 Kjente avvik fra mockupen

- Bunnfalmingen på Hjem er ikke implementert; siste rad kan ligge inntil bunnbryggen.
- «Avansert»-gruppen har ikke den hårfine rammen mockupen viser.
- Den roterende 270°-buen kan i enkelte stillbilder se ut som en hel ring fordi
  hvile-ringen ligger under. I bevegelse er gapet synlig.
- Stemmenavnene kommer fra den ekte stemmebasen (f.eks. «Ingrid – varm og rolig»),
  ikke mockupens «Nora · rolig».
- Talemodus har mer tomrom under teksten enn mockupen fordi emulatoren er 850 dp høy.

---

## 5. Hva som ikke kompilerte underveis (ærlig logg)

Første bygg feilet, deretter ble disse rettet:

1. `AcousticEchoCanceler` og `NoiseSuppressor` ble importert fra `android.media` i stedet
   for `android.media.audiofx`. → importene rettet.
2. `VibrationEffect.areEffectsSupported()` finnes ikke i den offentlige API-en.
   → `createPredefined` i try/catch med `createOneShot` som fallback.
3. `FontVariation.Settings` er `@ExperimentalTextApi`. → `@file:OptIn(...)` i `Type.kt`.
4. `AppSettings` hadde både `var haptics` og `fun setHaptics`, som kolliderer på JVM.
   → egne `updateX`-funksjoner.
5. `NimaySpace.x20` fantes ikke (20 dp heter `gutter`), og `border`-importen manglet.
6. `HttpNimayRepository.token` var `private set` og måtte kunne settes ved gjenoppretting
   av sesjon.

Etter rettelsene: `BUILD SUCCESSFUL` uten feil. Resterende advarsler er ubrukte imports.

---

## 6. Slik bygger og kjører du den

```powershell
$env:JAVA_HOME='C:\Prosjekter\nimay-assistant\.tools\jdk\jdk-21.0.13.1+2'
$env:Path="$env:JAVA_HOME\bin;$env:Path"
cd C:\Prosjekter\nimay-assistant\android
.\gradlew.bat assembleDebug

$adb='C:\Android\platform-tools\adb.exe'
& $adb install -r app\build\outputs\apk\debug\app-debug.apk
& $adb shell pm grant no.nimay.app android.permission.RECORD_AUDIO
& $adb shell am start -n no.nimay.app/.MainActivity
```

Voice Studio må kjøre på verten: `python -m nimay.voice_server --port 8088 --preload`.
Appen når den på `http://10.0.2.2:8088` (cleartext er bare tillatt for `10.0.2.2`,
`localhost` og `127.0.0.1` i `network_security_config.xml`).

---

## 7. Ekko-kansellering

Research og anbefaling ligger i **`research/09-android-aec.md`**. Kort:

- Plattform-AEC (`VOICE_COMMUNICATION` + `AcousticEchoCanceler`) er riktig førstevalg, og
  er koblet inn i `MicEngine.kt`.
- Den er ikke garantert av Android, har ingen tuning, og virker ikke på emulatoren.
- Neste steg er å måle ERLE, falsk barge-in og avbrytningslatens på fysisk telefon.
- Hvis målingen feiler: WebRTC AEC3 via `webrtc-audio-processing` 2.x (BSD-3) bak et
  `EchoCanceller`-grensesnitt. Ikke egen DSP.
