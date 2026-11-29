# Nimay — begrunnelse for designkonseptet

**Dato:** 28. november 2026
**Status:** Designkonsept. Ingenting er implementert. `mockups.html` er en visningsflate, ikke produktkode.

---

## 1. Retningen i korthet

**«Varm ro».** Varm nær-svart bakgrunn, én diskret aksentfarge (rav), og en temperaturregel som
forteller hvem som har ordet: **rav** når et menneske er i samtalen, **fjord** når maskinen
arbeider, **grått** når ingenting skjer. Det gir elleve talefaser et felles språk uten at
grensesnittet blir et fuglebur av farger — og det gir brukeren svar på det ene spørsmålet som
betyr noe i en talemodus: *hører den meg, eller holder den på med noe?*

---

## 2. Valg jeg tok, og hvorfor

| # | Valg | Begrunnelse |
|---|---|---|
| 1 | **Varm nær-svart** (`#14120F`) framfor kjølig svart eller ren `#000` | Kall blå-svart leser som utviklerverktøy. Varmen gjør flaten til et rom, ikke en skjerm. Ren `#000` gir «black crush» på OLED og gjør hairlines vanskelige. |
| 2 | **Tre meningsbærende farger**, ikke elleve | Hver fase har tekst + glyfe + form + kadens. Farge er det *siste* signalet, ikke det første. Det gjør systemet lesbart for alle, og rolig for alle. |
| 3 | **Ingen egen advarselsfarge** | En fjerde varm guloransje kolliderer målbart med rav (luminansforhold 1,11:1). Advarsler bruker rav + ikon + tekst. Færre farger = tydeligere språk. |
| 4 | **Fraunces til overskrifter + Schibsted Grotesk til tekst** | To familier med ulikt temperament gir «publiseringshus», ikke «tech-startup». Schibsted Grotesk er norsk-designet — det er identitet, ikke tilfeldig valg av nøytral sans. |
| 5 | **Kun én gradient i hele systemet** (nærværsgløden bak talevisualiseringen, maks 9 % alfa) | Nok til at flaten «puster», ikke nok til å bli AI-demo. Dokumentert med eksakte verdier og et tak. |
| 6 | **Daglinje i stedet for tre seksjoner på Hjem** | Avtaler, påminnelser og gjøremål er samme type informasjon i samme døgn. Én leseretning slår tre kortstabler. Skjermen blir ikke «stappfull» sjøl med seks innslag. |
| 7 | **Bare ett kort på Hjem** (handlelisten) | Kort er for *gjentatte, likeverdige* enheter. Alt annet er rader. Det er dette som gjør at skjermen kan romme mye uten å se full ut. |
| 8 | **Stor taleknapp i egen bunnbrygge** (96 dp) | Må kunne treffes med tommelen uten å se. Appen brukes av barn og av en partner som ikke er teknisk. «Skriv i stedet» ligger rett under — tekstchat er aldri mer enn ett trykk unna. |
| 9 | **Talemodus er et lag over Hjem, ikke en femte fane** | ChatGPT fjernet nettopp fullskjerms-talemodus fordi skjermbyttet føltes som et brudd. Samtalen er én flate. Laget kan kollapses uten å avslutte. |
| 10 | **Kø vises som posisjon og årsak — aldri som linje** | En posisjon er en kjent størrelse. En fremdriftslinje for kø er en løgn. Modellasting viser derimot *reell* fremdrift, fordi byte faktisk kan telles. Forskjellen er synlig i mockupen. |
| 11 | **Feil bryter ringen i to buer** | Feil skilles på *form*, ikke bare farge. En ring som fortsetter å snurre etter at noe feilet, er det tydeligste løgnen et grensesnitt kan fortelle. |
| 12 | **Flaten kan stå helt stille** | Når Nimay venter, laster eller er offline, er det null bevegelse. Rolighet er det dyreste signalet — og det sparer batteri på en telefon med 6720 mAh. |
| 13 | **`kant/felt` er målbart synligere enn vanlig mørk design** (3,65:1) | Familien bruker appen på kjøkkenbenken, i bilen og i halvmørket. En «elegant» nesten-usynlig feltkant er et tilgjengelighetsproblem. Det koster litt eleganse og er verdt det. |
| 14 | **Fokusring med 2 dp luft** | Da måles kontrasten mot bakgrunnen (15,23:1) i stedet for mot knappeflaten (1,40:1, som ville feilet). Detalj, men det er forskjellen mellom «fungerer» og «ser ut som det fungerer». |
| 15 | **Alle kontrastpar er regnet ut, ikke vurdert** | 16 tekstpar og 10 UI-par er verifisert med WCAG-formelen. Tre feil ble funnet og rettet underveis (feltkant, fokusring mot rav, advarsel mot aksent). |

---

## 3. Valg jeg forkastet, og hvorfor

| Forkastet | Hvorfor |
|---|---|
| **AI-lilla `#7C3AED` / `#6366F1`** (verktøyets egen anbefaling) | Den mest brukte fargen i kategorien. Leser som «enda en LLM-wrapper», ikke som et produkt med egen identitet. |
| **Inter som brødtekst** (også anbefalt) | Nøytral, korrekt og fullstendig uten personlighet. Byttet til norsk-designet grotesk. |
| **«Exaggerated Minimalism»** (anbefalt stil) | En landingsside-stil: enorme overskrifter, ekstrem negativ plass. Feil for en app som skal brukes daglig på en smal skjerm. |
| **Glassmorfisme / blur-lag** | Koster GPU på Mali-G615 MC2, og gjør kontrast vanskelig å garantere. Én enkel scrim gjør samme jobb. |
| **Fullskjerms orb** | ChatGPT fjernet det. Vår visualisering er kompakt — Gemini krympet sin av samme grunn: plassen skal gå til innholdet. |
| **Konstant pulserende bakgrunn / partikler** | Batteri, distraksjon, og det motsatte av «rolig». |
| **Berøringsfrie statuslinjer med prosent** | Falsk presisjon. Se punkt 10 over. |
| **Material 3-komponenter i standardform** (`Card`, `NavigationBar`, `TopAppBar`, `FAB`) | Vi beholder M3 som *grunnmur* (tilgjengelighet, semantikk, systemintegrasjon) og overstyrer farger, typografi, former og bevegelse. Egne komponenter for taleknapp, faseindikator, daglinje og composer. |
| **Dynamisk farge (`dynamicColor`)** | Familien skal se det samme på alle familiens telefoner. Identitet slår tilpasning. |
| **Egen `BottomSheet` med drag-only lukking** | Fungerer dårlig for barn og for skjermleser. Kollaps har både håndtak *og* knapp. |
| **Emoji som ikoner** | Inkonsistent på tvers av enheter, og skjermlesere leser dem ulikt. |
| **Fem fargekodede faser i tillegg til ikoner** | Overflødig. Form + tekst + kadens gjør jobben. |

---

## 4. Hva som må testes på ekte Android-enhet før godkjenning

Ingenting av dette kan avgjøres i en nettleser eller i et designverktøy.

### 4.1 Skjermstørrelser og tetthet

- **360 dp** (referansen) på Moto G86 Power — er 20 dp skjermkant riktig, eller føles den for vid?
- **320 dp** (små enheter, f.eks. eldre Redmi) — bryter «God morgen, Ingrid» på 30 sp over to linjer på en pen måte? Gjør `title/l` det samme?
- **412–430 dp** (Pixel 7a, OnePlus Nord CE 3) — blir daglinjen for luftig? Skal teksten kappes på 48 tegn, eller skal margen vokse?
- **Brett/utfolding** ved 600 dp+ — er bunnbryggen riktig, eller skal Hjem bli to spalter?
- **Lange norske sammensatte ord** («barnehageåpningstider», «sykkelhengerfestet») i alle rader og i chatten — ingen skal kunne klippes.

### 4.2 Systemnavigasjon og innsetninger

- **Gestnavigasjon vs. treknapps navigasjon** — bunnbryggen må ikke kollidere med gestindikatoren. Sjekk `navigationBarsPadding()` på begge.
- **Edge-to-edge og hulrom** (kamerahull, hjørneradius på skjermen) — statuslinjetekst og tilbakeknapp i talemodus skal ikke ligge under noe.
- **Predictive back** — talemodus må håndtere tilbake-gesten slik at den *kollapser* laget i stedet for å avslutte samtalen.
- **Tastaturet i tekstchat** — `imePadding()`: forskyver composer seg riktig, eller legger den seg under tastaturet? Forskyver den hele chatte-historikken slik at leseposisjonen hopper?
- **Systemets mørke/lyse modus** — skal appen følge systemet eller alltid starte mørkt? (Anbefaling: følg systemet, men mørk er standard i innstillingene.)

### 4.3 Tilgjengelighet

- **TalkBack:** blir faseendringene annonsert *én* gang og i riktig rekkefølge (status → fase → transkripsjon → handlinger)? Blir de støyende når fasene kommer tett? Er `liveRegion = Polite` riktig, eller må vi coalesce hardere?
- **Tekstskalering 1,3 / 1,5 / 2,0** — dette er den mest sannsynlige kilden til feil. Sjekk: daglinjen, innstillingsradene, taleknappens etikett, bunnbryggen, queue-boksen. Ingenting skal klippes, og bunnbryggen må måles på nytt.
- **Redusert bevegelse** (`ANIMATOR_DURATION_SCALE = 0`) — blir ringen faktisk helt stille? Forsvinner all informasjon, eller står fasen fortsatt lesbar?
- **Bryteren «Kjenn at Nimay svarer»** — vises den bare når `VibrationEffect.areEffectsSupported()` er sann? Oppleves `EFFECT_TICK` som en «tick» på denne telefonen, eller som en summing?
- **Kontrast i sollys** — 360 dp-skjermen utendørs. Er `tekst/tertiær` (5,51:1) lesbar, eller må den opp et hakk?
- **Fargeblindhet** — rav vs. fjord er nære i luminans (1,06:1). Test med deuteranopi-simulering: er fasene fortsatt entydige via tekst + form? (Designet skal tåle det, men det må bekreftes.)

### 4.4 Bevegelse og ytelse

- **Faseoverganger ved 120 Hz** — hakker ringen? Skal amplitude-ring og barer kjøres på `graphicsLayer`/`drawBehind` framfor recomposition?
- **Talevisualiseringen under faktisk TTS** — følger barene utnivået troverdig, eller ser det ut som støy? Kalibrer attack/release (80/220 ms er et anslag, ikke en måling).
- **Latens i avbrytelse** — fra trykk til lyden faktisk stopper. Over ~150 ms føles det som at appen ignorerer deg. Dette er den viktigste enkeltmålingen i hele talemodus.
- **Fasepresisjon** — kommer `tenker → snakker` faktisk i det første lydbufferen er klar, eller henger UI-et etter? Er det UI eller runtime som er tregest?
- **Baseline profile** — kaldstart på Hjem. En talemodus som hakker i åpningen ødelegger premium-følelsen mer enn noen fargefeil.
- **Termisk og batteri** — står flaten *helt* stille i `offline` og `venter i kø` etter 10 minutter? Ingen skjult animasjonsloop.

### 4.5 Typografi (kan ikke avgjøres i mockupen)

- **Fraunces faktisk rendret** på Android — er `SOFT 40 / WONK 0` den rolige varianten vi vil ha, eller blir den for «sjarmerende»? Dette er det valget som lettest blir feil.
- **Schibsted Grotesk** — æøå i alle vekter, `tabular-nums` i tid og datoer, og hvordan den oppfører seg ved 200 % tekstskalering.
- **Fallback** før fontene er lastet (første oppstart) — ser det akseptabelt ut, eller må vi laste fontene med appen?

### 4.6 Lyd

- **Bluetooth-headsett** — følger faseindikatoren riktig ruting? Blir «lytter» vist når mikrofonen faktisk er aktiv, eller når vi *tror* den er det?
- **AEC / ekkoutfall** — kan brukeren avbryte mens Nimay snakker på høyttaler uten at Nimay hører seg selv?

---

## 5. Hva som ikke er designet i denne fasen

Bevisst utenfor omfang, men må på plass før implementering:

- Onboarding og oppsett av assistentrollen.
- Familieadministrasjon (invitasjon, roller, barnebegrensninger) — bare oppsummeringsraden er vist.
- Varsler og proaktive meldinger utenfor appen.
- Widget og hurtiginnstillinger.
- Alle feil- og gjenopprettingsflyter utover den ene feilfasen.
- Lydinnstillinger utover stemmevalg.
- Nynorsk.

---

## 6. Spørsmål som må besvares før godkjenning

1. **Fraunces** som overskriftserif — det mest gjenkjennelige og lettest omstridte valget. Behold eller bytt?
2. **20 dp skjermkant** framfor Material-standardens 16 dp?
3. **`kant/felt` på `#786C5B`** — en mer synlig feltkant enn vanlig mørk design. Aksepteres avveiningen mot tilgjengelighet?
4. **Stemmenavn** — Nora (rolig), Emil (leken), Saga (lese). Navn er identitet, men de binder oss.
5. **Kollapsbar talemodus** i v1, eller for mye for familien?
6. **Hjem ruller** — handlelisten ligger rett under daglisten. Er det riktig, eller skal Hjem være helt uten scroll med en sammenfattet handleliste-rad i stedet?
