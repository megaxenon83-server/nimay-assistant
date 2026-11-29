# Plan: tale-modus v2

**Dato:** 29. november 2026
**Status:** Forslag. Ingenting er bygget ennå.
**Bakgrunn:** 0.6.0 virker – samtalen går av seg selv. Tilbakemeldingene dine viser at *opplevelsen* ikke er god nok ennå.

---

## 1. Det du meldte, og hva det egentlig handler om

| Det du sa | Roten til problemet |
|---|---|
| «0,9 s blir stressende» | Terskelen er fast og kort. Den må opp, og den må variere med hva du sier. |
| «Sier jeg *ehmmm*, tar hun det som pause» | Vi ser bare stillhet, ikke om setningen er ferdig. En nøling er stillhet for oss. |
| «Skjermen holder seg ikke i live» | Vi har aldri bedt Android holde skjermen våken. |
| «Vil ha ChatGPT-lignende UI» | Vi har et eget skjermbilde med en sirkel. ChatGPT har gått bort fra det. |
| «Logg så du kan se hva som sies» | Vi har ingen observabilitet i appen – jeg ser bare at noe feiler, ikke hva. |

---

## 2. Slik gjør ChatGPT det (undersøkt nå)

Tre ting er verdt å kopiere, og én ting er verdt å *ikke* kopiere:

**Verdt å kopiere**

1. **Status i klartekst.** Skjermen viser om den lytter, hører deg eller svarer – og reagerer synlig når du begynner å snakke ([OpenAI-patentet om visuelle signaler](https://patentlyze.com/patent/openai-visual-cues-ai-voice-conversations/)).
2. **Den venter når du tenker.** Den viktigste endringen i GPT-Live er at den **ikke lenger svarer med en gang du pauser midt i en setning** – den venter til tanken er ferdig ([mezha](https://mezha.ua/en/news/gpt-live-1-voice-mode-313064/), [New Atlas](https://newatlas.com/ai-humanoids/chatgpt-ai-assistant-shut-up)).
3. **Avbrytelse koster ingenting.** Snakker du mens den snakker, stopper den midt i ordet ([WaveSpeed om full-duplex](https://wavespeed.ai/blog/audio-and-voice-models/full-duplex-voice-agent-interruptions/)).

**Ikke kopier**

4. **Den store orben er fjernet.** ChatGPT flyttet tale-modus **inn i selve chatvinduet** – ingen egen orbskjerm lenger ([PCMag](https://me.pcmag.com/en/ai/33724/chatgpt-brings-voice-mode-into-conversations-no-separate-interface)). Å bygge en separat orbskjerm nå ville vært å kopiere noe de nettopp forlot.

**Fagprinsippet bak:** tur-deteksjon må skille «ferdig med tanken» fra «tenker fortsatt». En fullstendig tanke skal få svar; en tanke som henger i luften skal få tålmodighet ([UX-mønstre for full-duplex](https://aiskill.market/blog/full-duplex-voice-ux-interruptions-backchannels)). Backchannels – «mm», «ja», «åja» – skal **ikke** behandles som avbrytelse eller som et svar.

---

## 3. Planen

### P0 – Det som plager deg nå (bygger jeg først)

**3.1 Terskelen til 1,5 s, og dynamisk etterpå**

- Grunnstille: **1,5 s** stillhet, som du ba om.
- Ny regel: hvis transkripsjonen **slutter med en nøling** («eh», «hmm», «altså», «liksom», «ikke sant», «og», «men», «så»), venter vi **ett ekstra vindu på 1,5 s** før vi svarer.
- Er ytringen lengre enn 15 s, avslutter vi uansett.

Dette er billig: vi transkriberer ved 1,5 s, ser på siste ord, og venter bare hvis ordet er en nøling. Ingen ny modell, ingen ekstra nettverksrunde.

**3.2 Skjermen holdes våken**

`FLAG_KEEP_SCREEN_ON` settes når samtalen starter og fjernes når den avsluttes. Enkelt, men helt nødvendig – en assistent du må vekke er ikke en assistent.

**3.3 Logg og statistikk – både i appen og på tjeneren**

Dette er den viktigste investeringen, fordi den gjør alle senere forbedringer målbare.

*På tjeneren* – én linje per tur i `data/turns.jsonl`:

```json
{"tur": 42, "start": "...", "slutt_lytting_ms": 1520, "stt_ms": 1660,
 "stt_tekst": "legg melk på handlelisten", "llm_forste_token_ms": 210,
 "llm_ms": 900, "tts_forste_lyd_ms": 480, "tts_ms": 2100,
 "svar": "La til melk på handlelisten.", "verktoy": ["legg_til_handleliste"],
 "avbrutt": false, "feil": null}
```

*I appen* – ny skjerm **Innstillinger → Diagnostikk**:

- siste 50 turer med det som ble sagt, svaret, og tidsbruk per ledd
- tellere: antall turer, andel avbrutt, andel feil, median/trefiredel latens
- **«Del logg»** – eksporterer JSON + de siste lydklippene (WAV) til deling, så du kan sende meg dem
- **«Lagre siste opptak»** – beholder rådata for én tur

Da kan jeg se nøyaktig hva som ble sagt og hvor tiden gikk, i stedet for å gjette.

### P1 – ChatGPT-lignende UI

**3.4 Tale som modus i chatten, ikke egen skjerm**

I stedet for dagens egen skjerm: en **lytteflate nederst i samtaleskjermen** som utvides når du starter tale.

| Element | Oppførsel |
|---|---|
| **Statuslinje** | «Lytter …» → «Hører deg» → «Tenker …» → «Snakker …», med farge per tilstand |
| **Puls** | Reagerer på mikrofonnivå når den lytter, på avspillingsnivå når den snakker |
| **Teksting** | Det du sa vises ordrett, deretter svaret – samme tekst som leses høyt |
| **Avbryt** | Ett trykk på flaten mens den snakker = stopp og lytt |
| **Mikrofonen av** | Demper innspilling uten å avslutte samtalen |
| **Avslutt** | Tilbake til tekst, med hele samtalen bevart |
| **Push-to-talk** | Hold inne for å snakke – for støyende rom der VAD svikter |

### P2 – Fart og naturlighet

**3.5 Streaming hele veien**
I dag venter vi på hele svaret før første lyd. Vi har allerede `/api/speak/stream`, men den brukes ikke. Planen:

```
LLM-token → setningsdeler → TTS per setning → avspilling
```

Mål: **første lyd innen 1,2 s** etter at du er ferdig med å snakke. I dag ligger vi på rundt 4–5 s for et middels langt svar.

**3.6 Nølinger og backchannels**

- Nølinger skal aldri avslutte en tur (se 3.1).
- «Mm», «ja», «åja» mens Nimay snakker skal **ikke** avbryte – bare når det kommer en reell setning (minst 0,4 s sammenhengende tale).

**3.7 Personlighet i tale**
Kortere svar når hun snakker enn når hun skriver. Én til to setninger er nok; lange svar er vanskelige å lytte til.

### P3 – Robusthet

**3.8 Ekko og støy**
Høyttaler → mikrofon gir falsk avbrytelse. Vi bruker allerede `VOICE_COMMUNICATION` og AEC når den finnes, men vi bør verifisere med høyttaler på ekte telefon, og legge inn en referanse av det vi spiller av slik at vi ikke hører oss selv.

**3.9 Tydelig feilmodus**
Er tjeneren nede midt i en samtale: si det med stemme, ikke bare med tekst.

---

## 4. Rekkefølge og omfang

| # | Tiltak | Omfang | Hvorfor først |
|---|---|---|---|
| 1 | 1,5 s + nølingsvent | lite | Det du merker mest, og jeg kan gjøre det i dag |
| 2 | Skjerm våken | lite | Trivielt, men ødeleggende når det mangler |
| 3 | Logg og statistikk | middels | Gjør alt annet målbart |
| 4 | ChatGPT-lignende UI | stort | Størst visuell forskjell |
| 5 | Streaming LLM→TTS | middels | Beste følelse av fart |
| 6 | Backchannels, støy, feilmodus | middels | Siste finpuss |

---

## 5. Det jeg selv vil legge til (ikke bestilt, men verdt det)

1. **Latensbudsjett med varsel.** Hvis en tur bruker over 6 s, skal loggen flagge det, så vi ser regresjoner umiddelbart.
2. **Mikrofonkvalitet.** Vi tar opp 16 kHz. For nb-whisper er 16 kHz riktig, men vi bør sjekke om telefonen gir deg 48 kHz som vi ned-sampler pent, eller noe dårligere.
3. **Korttidsminne i samtalen.** I dag sender vi maks 12 meldinger. En samtale på 20 turer glemmer begynnelsen. Vi bør oppsummere eldre deler.
4. **Personvern i loggen.** Loggen inneholder det familien sier. Den må ligge lokalt, roteres, og slettes med én knapp – aldri sendes noe sted uten at du trykker «del».
5. **Nattmodus.** Når klokka er over 23, kortere svar og lavere stemmevolum.

---

## 6. Det jeg trenger å vite før jeg bygger

1. **Logg-omfang:** skal jeg beholde lydklipp for de siste 10 turene (nyttig for feilsøking, men de ligger på telefonen), eller bare tekst og tider?
2. **UI:** skal tale være en modus **i** samtaleskjermen (som ChatGPT gjør nå), eller vil du fortsatt ha en egen fullskjerm når du snakker?
3. **Push-to-talk:** vil du ha det som ekstra valg, eller bare automatisk VAD?
