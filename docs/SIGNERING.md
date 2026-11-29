# Signering av Android-appen

Appen signeres med **én fast nøkkel**. Det er ikke valgfritt: Android godtar bare
oppdateringer som er signert med samme nøkkel som den installerte versjonen. Uten
nøkkelen må brukerne avinstallere appen og miste data for å få nye versjoner.

## Hvor nøkkelen ligger

| Fil | Plassering | I git? |
|---|---|---|
| `nimay-release.jks` | `%USERPROFILE%\.nimay\` | **Nei** |
| `keystore.properties` | `%USERPROFILE%\.nimay\` | **Nei** |

Begge er gitignorert. Nøkkelen er RSA 4096, gyldig til 2054, alias `nimay`.

**Sertifikatets SHA-256-fingeravtrykk skal alltid være:**

```
D7:19:5B:B4:A1:47:C3:43:30:EA:81:61:B0:3C:3D:A4:6A:FF:E9:F8:6A:CA:78:16:80:E1:17:E2:5D:3E:4E:99
```

Sjekk med:

```powershell
& "C:\Android\build-tools\35.0.0\apksigner.bat" verify --print-certs `
  android\app\build\outputs\apk\release\app-release.apk
```

## Lag sikkerhetskopi — nå

Mister du `.jks`-filen eller passordet, er det **slutten på oppdateringer** for
alle som har installert appen. Ta en kopi som ikke ligger på samme disk:

1. Kopier `%USERPROFILE%\.nimay\nimay-release.jks` og `keystore.properties`
   til en kryptert beholder (passordhvelv, kryptert minnepenn, eller
   Vaultwarden-instansen som allerede kjører på serveren).
2. Verifiser at kopien kan åpnes: `keytool -list -keystore <kopi>`.
3. Skriv ned passordet et sted du finner det om fem år.

## GitHub Actions

For at CI skal kunne bygge signerte APK-er, legg inn to repository secrets:

| Secret | Innhold |
|---|---|
| `NIMAY_KEYSTORE_BASE64` | `base64 -w0 nimay-release.jks` (én linje) |
| `NIMAY_KEYSTORE_PASSWORD` | passordet fra `keystore.properties` |

```powershell
# lag base64 på Windows
[Convert]::ToBase64String([IO.File]::ReadAllBytes("$env:USERPROFILE\.nimay\nimay-release.jks")) | Set-Content keystore.b64
# lim inn i GitHub → Settings → Secrets and variables → Actions
# slett keystore.b64 etterpå
```

Uten disse secret-ene feiler release-workflowen med en tydelig melding i stedet
for å publisere en usignert APK.

## Versjonsnummer

`versionCode` i `android/app/build.gradle.kts` må øke for hver release. Android
nektet å installere en APK med lavere eller lik `versionCode` over en eksisterende
installasjon. `versionName` er det brukeren ser.

| Felt | Regel |
|---|---|
| `versionCode` | heltall, alltid oppover |
| `versionName` | semantisk, f.eks. `0.3.1` |

## Overgang fra debug- til release-APK

Fram til og med v0.1.0 ble det publisert en **debug**-signert APK. Den kan ikke
oppdateres med en release-signert APK. Brukere som installerte v0.1.0 må:

1. Avinstallere Nimay (innstillinger forblir i backend, men lokale innstillinger
   og token forsvinner).
2. Installere den nye APK-en og pare på nytt.

Fra v0.3.0 og framover er alle oppdateringer sømløse.
