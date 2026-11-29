# Nimay

Lokal, norsk, familiebasert AI-assistent. Dette repoet inneholder **fase 0 (kartlegging)** og **fase 1 (stemmeforskning)** – ikke produktet.

## Start her

| Vil du … | Åpne |
|---|---|
| Lese hva vi fant og hva som er målt | [`docs/00-RAPPORT-FASE-0-1.md`](docs/00-RAPPORT-FASE-0-1.md) og [`docs/01-RAPPORT-FASE-1B.md`](docs/01-RAPPORT-FASE-1B.md) |
| Høre ti norske stemmer (fase 1C) | [`samples/voices/index.html`](samples/voices/index.html) |
| Høre fire stemmepersonligheter (fase 1B) | [`samples/personas/index.html`](samples/personas/index.html) |
| Høre ZONOS3 på Arc | [`samples/zonos3-ggml/`](samples/zonos3-ggml/) |
| **Høre på stemmene** (dette er godkjenningspunktet) | [`samples/index.html`](samples/index.html) |
| Se designkonseptet for appen | [`docs/design/mockups.html`](docs/design/mockups.html) og [`docs/design/DESIGN.md`](docs/design/DESIGN.md) |
| Lese detaljresearch | [`research/01-tts-landskap.md`](research/01-tts-landskap.md), [`02-s2s-og-sanntid.md`](research/02-s2s-og-sanntid.md), [`03-arc-stack-stt-llm.md`](research/03-arc-stack-stt-llm.md), [`04-android-offline-og-ui.md`](research/04-android-offline-og-ui.md) |

## Kort oppsummert

- **VoxCPM2 (Apache-2.0, 2B)** er den eneste modne, norske, kommersielt trygge TTS-modellen. Den kjører på RTX 4080 **og** på Intel Arc B580 – på Arc først etter en 6-linjers patch, fordi pakken avviser `xpu`.
- **Chatterbox ML V3 (MIT, 500M)** er raskere (RTF 1,06), lettere (3,9 GB VRAM) og mer forståelig (7,2 % WER) – men har ikke streaming og er arkivert oppstrøms.
- **Piper** er fortsatt mest forståelig (6,0 % WER) og 18× raskere enn sanntid på CPU – men monoton.
- **Hovedproblemet er ikke kvalitet, men at modellene noen ganger ikke stopper.** Enkelte kall kjørte til token-taket: 130 sekunder på én setning, mot 6 sekunder på neste.
- **ZONOS3-Mini er blokkert** av en feil i `transformers` (ZAC-tokenizer ikke registrert). Den er fortsatt mest spennende for Arc og Android.

## Mapper

```
docs/          rapport + designkonsept
research/      fire researchrapporter med kilder
samples/       lydprøver per modell + index.html (sammenligning)
demo/          testkorpus og demoutdata
tools/         alle skript som er kjørt (bench, WER, demo, fjernstyring)
envs/          Python-miljøer per modell (ikke i git)
log/           kjørelogger (grunnlaget for tallene i rapporten)
```

## Forutsetninger

Python 3.11, NVIDIA-driver ≥ 621 (4080-maskinen), Intel Arc-driver ≥ 32.0.101.8974 (B580-maskinen), SSH aktivert på Windows-vert. Se rapportens §7 for reproduserbare kommandoer.

## Ikke gjort

Ingen eksisterende installasjon (OMP Bridge, PolyStrata, Desktop, Android-prosjekter, Docker-tjenester) er endret. Backend, hukommelse, kø, tillatelser og Android-app er **ikke bygget** – bare planlagt.

## Release-regler (prosjektregel)

- **Hver patch gir en ny release.** Ingen endring merges til `main` uten at det kommer en ny tag og release.
- **Alle apper legges ved i hver release**, også de som ikke er endret, slik at brukeren alltid kan laste ned en komplett, fungerende versjon fra én side.
- **Arc B580-maskinen oppdaterer seg selv** etter publisering: en planlagt oppgave sjekker GitHub hvert 30. minutt og installerer ny versjon hvis den finnes.

Publiser en ny versjon:

```powershell
tools\release.ps1 -Versjon 0.1.1 -Notat "Rettet QR-paring for Android 13"
```

eller push en tag, så bygger GitHub Actions APK og Windows-pakken og lager releasen:

```powershell
git tag v0.1.1 && git push origin v0.1.1
```

Sjekksummer (`SHA256SUMS.txt`) legges ved hver release.
