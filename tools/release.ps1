# Publiserer en ny Nimay-release til GitHub.
#
# Prosjektregel: hver patch skal gi en ny release, og ALLE apper skal legges ved
# i hver release - også de som ikke er endret - slik at brukeren alltid kan laste
# ned en komplett, fungerende versjon fra én side.
#
#   tools\release.ps1 -Versjon 0.1.1 -Notat "Rettet QR-paring"
#
# Token hentes fra miljovariabelen GITHUB_TOKEN, eller fra
# %USERPROFILE%\.nimay\github_token (utenfor repoet).

param(
    [Parameter(Mandatory = $true)][string]$Versjon,
    [string]$Notat = "",
    [switch]$HoppOverBygg
)

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$Dist = Join-Path $Root 'dist'
$Repo = 'megaxenon83-server/nimay-assistant'

function Get-Token {
    if ($env:GITHUB_TOKEN) { return $env:GITHUB_TOKEN }
    $p = Join-Path $env:USERPROFILE '.nimay\github_token'
    if (Test-Path $p) { return (Get-Content $p -Raw).Trim() }
    throw "Mangler GitHub-token. Sett GITHUB_TOKEN eller legg den i $p"
}

$Token = Get-Token
$Headers = @{
    Authorization          = "Bearer $Token"
    'User-Agent'           = 'nimay-release'
    Accept                 = 'application/vnd.github+json'
    'X-GitHub-Api-Version' = '2022-11-28'
}

Write-Host "=== Nimay release $Versjon ==="
New-Item -ItemType Directory -Force -Path $Dist | Out-Null

# --- 1. Bygg appene ---
if (-not $HoppOverBygg) {
    $gradlew = Join-Path $Root 'android\gradlew.bat'
    if (Test-Path $gradlew) {
        Write-Host "Bygger signert Android-APK (release) ..."
        $env:JAVA_HOME = 'C:\Prosjekter\nimay-assistant\.tools\jdk\jdk-21.0.13.1+2'
        $env:PATH = "$env:JAVA_HOME\bin;$env:PATH"
        Push-Location (Join-Path $Root 'android')
        & .\gradlew.bat assembleRelease --console=plain -q
        $rc = $LASTEXITCODE
        Pop-Location
        if ($rc -ne 0) { throw "Android-bygget feilet (kode $rc)" }
    } else {
        Write-Warning "Fant ikke android\gradlew.bat - hopper over APK-bygg"
    }

    Write-Host "Pakker Windows-tjeneren ..."
    $stage = Join-Path $Root '.stage\nimay-server'
    if (Test-Path (Join-Path $Root '.stage')) { Remove-Item (Join-Path $Root '.stage') -Recurse -Force }
    New-Item -ItemType Directory -Force -Path $stage | Out-Null
    robocopy (Join-Path $Root 'nimay') (Join-Path $stage 'nimay') /E /NFL /NDL /NJH /NJS /XD __pycache__ | Out-Null
    robocopy (Join-Path $Root 'installer') $stage /E /NFL /NDL /NJH /NJS /XF build-installer.ps1 | Out-Null
    Copy-Item (Join-Path $Root 'README.md'), (Join-Path $Root 'LICENSE') $stage -Force
    robocopy (Join-Path $Root 'docs') (Join-Path $stage 'docs') /E /NFL /NDL /NJH /NJS | Out-Null
    Copy-Item (Join-Path $Root 'tools\hosts.example.json') $stage -Force -ErrorAction SilentlyContinue
    # ta med hjelpeverktoyene (release, oppdatering, pinnrotering) men aldri hosts.json
    robocopy (Join-Path $Root 'tools') (Join-Path $stage 'tools') /E /NFL /NDL /NJH /NJS /XF hosts.json *.log | Out-Null
    $zip = Join-Path $Dist "Nimay-Server-$Versjon-windows.zip"
    Remove-Item $zip -ErrorAction SilentlyContinue
    Compress-Archive -Path (Join-Path $stage '*') -DestinationPath $zip -CompressionLevel Optimal

    $apkSrc = Join-Path $Root 'android\app\build\outputs\apk\release\app-release.apk'
    if (Test-Path $apkSrc) {
        Copy-Item $apkSrc (Join-Path $Dist "Nimay-Android-$Versjon.apk") -Force
    }
}

# --- 2. Alle apper skal med, hver gang ---
$assets = @()
$apk = Get-ChildItem $Dist -Filter "Nimay-Android-$Versjon.apk" -ErrorAction SilentlyContinue
$zip = Get-ChildItem $Dist -Filter "Nimay-Server-$Versjon-windows.zip" -ErrorAction SilentlyContinue
if (-not $apk) { throw "Android-APK mangler for $Versjon - hver release skal inneholde alle apper" }
$assets += $apk
if ($zip) { $assets += $zip }

# sjekksummer
$sums = foreach ($a in $assets) {
    "{0}  {1}" -f (Get-FileHash $a.FullName -Algorithm SHA256).Hash.ToLower(), $a.Name
}
$sumFile = Join-Path $Dist 'SHA256SUMS.txt'
$sums | Set-Content $sumFile -Encoding ascii
$assets += Get-Item $sumFile

Write-Host "Vedlegg:"
$assets | ForEach-Object { Write-Host ("  {0}  ({1} MB)" -f $_.Name, [math]::Round($_.Length / 1MB, 1)) }

# --- 3. Lag release ---
$body = @"
## Nimay $Versjon

$Notat

### Last ned

| App | Fil | Merknad |
|---|---|---|
| Android | ``Nimay-Android-$Versjon.apk`` | Signert med prosjektets faste nokkel, sa den kan oppdateres over tidligere versjoner. Krever Android 12+. |
| Windows-tjener | ``Nimay-Server-$Versjon-windows.zip`` | Pakk ut, kjor ``setup-nimay.ps1`` en gang, deretter ``NimayServer.cmd``. |

Windows-tjeneren laster ned PyTorch og VoxCPM2 (~13 GB) ved forste oppsett.
Alt kjorer lokalt - ingen sky, ingen API-nokler.

### Slik parer du telefonen

1. Start ``NimayServer.cmd``. En QR-kode apnes automatisk.
2. Skann den i Nimay-appen, eller skriv inn de 10 tegnene manuelt.
3. Appen far et eget token og ser familiens stemmer.

Tailscale-adressen ligger ogsa i QR-koden, sa appen virker pa mobilnett.

### Sjekksummer

``SHA256SUMS.txt`` ligger vedlagt.

---
*AI-generert tale skal merkes som AI-generert. Se ``docs/04-DISTRIBUSJON.md``.*
"@

$payload = @{ tag_name = "v$Versjon"; name = "Nimay $Versjon"; body = $body; draft = $false; prerelease = $false } | ConvertTo-Json
try {
    $release = Invoke-RestMethod -Uri "https://api.github.com/repos/$Repo/releases" -Method POST -Headers $Headers -Body $payload -ContentType 'application/json' -TimeoutSec 60
} catch {
    # finnes tag-en allerede: bruk den eksisterende releasen i stedet
    Write-Host "Releasen finnes fra for - bruker den."
    $release = Invoke-RestMethod -Uri "https://api.github.com/repos/$Repo/releases/tags/v$Versjon" -Headers $Headers -TimeoutSec 60
}
Write-Host "Release: $($release.html_url)"

# --- 4. Last opp alle vedlegg ---
$uploadBase = $release.upload_url.Split('{')[0]
foreach ($a in $assets) {
    $url = "${uploadBase}?name=$([uri]::EscapeDataString($a.Name))"
    Write-Host "  laster opp $($a.Name) ..."
    $bytes = [IO.File]::ReadAllBytes($a.FullName)
    Invoke-RestMethod -Uri $url -Method POST -Headers $Headers -Body $bytes -ContentType 'application/octet-stream' -TimeoutSec 600 | Out-Null
}

Write-Host ""
Write-Host "Ferdig: $($release.html_url)"
