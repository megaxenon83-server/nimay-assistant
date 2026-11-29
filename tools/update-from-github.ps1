# Oppdaterer en Windows-maskin til nyeste Nimay-release fra GitHub.
#
# Prosjektregel: etter at en ny release er publisert, skal Arc B580-maskinen
# oppdatere seg selv om det er nodvendig. Dette skriptet gjor nettopp det:
# sammenligner installert versjon med nyeste release, laster ned Windows-pakken
# hvis den er nyere, pakker den ut og restarter tjeneren hvis den kjorer.
#
#   tools\update-from-github.ps1 -InstallDir F:\nimay\app
#
# Kan kjores manuelt eller fra en planlagt oppgave (se install-update-task.ps1).

param(
    [string]$InstallDir = "F:\nimay\app",
    [string]$Repo = "megaxenon83-server/nimay-assistant",
    [switch]$Restart,
    [switch]$Stille
)

$ErrorActionPreference = 'Stop'
$VersionFile = Join-Path $InstallDir 'version.txt'
$LogFile = Join-Path $InstallDir 'update.log'

function Log($msg) {
    $line = "[{0}] {1}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $msg
    if (-not $Stille) { Write-Host $line }
    New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null
    Add-Content -Path $LogFile -Value $line -ErrorAction SilentlyContinue
}

$headers = @{ 'User-Agent' = 'nimay-updater'; Accept = 'application/vnd.github+json' }
if ($env:GITHUB_TOKEN) { $headers.Authorization = "Bearer $env:GITHUB_TOKEN" }

try {
    $release = Invoke-RestMethod -Uri "https://api.github.com/repos/$Repo/releases/latest" -Headers $headers -TimeoutSec 30
} catch {
    Log "kunne ikke hente nyeste release: $($_.Exception.Message)"
    exit 1
}

$latest = $release.tag_name.TrimStart('v')
$current = if (Test-Path $VersionFile) { (Get-Content $VersionFile -Raw).Trim() } else { "0.0.0" }
Log "installert: $current | nyeste: $latest"

if ([version]$latest -le [version]$current) {
    Log "ingen oppdatering nodvendig"
    exit 0
}

$asset = $release.assets | Where-Object { $_.name -like 'Nimay-Server-*-windows.zip' } | Select-Object -First 1
if (-not $asset) {
    Log "fant ingen Windows-pakke i release $latest"
    exit 1
}

$tmp = Join-Path $env:TEMP ("nimay-" + [guid]::NewGuid().ToString('N').Substring(0, 8) + ".zip")
$staging = Join-Path $env:TEMP ("nimay-new-" + [guid]::NewGuid().ToString('N').Substring(0, 8))
Log "laster ned $($asset.name) ($([math]::Round($asset.size / 1MB, 1)) MB)"
Invoke-WebRequest -Uri $asset.browser_download_url -OutFile $tmp -Headers $headers -TimeoutSec 600
Expand-Archive -Path $tmp -DestinationPath $staging -Force
Remove-Item $tmp -Force

# Tjeneren kjorer fra samme mappe. Den ma stoppes for vi overskriver filene.
# Fra v0.4.0 er den en ekte Windows-tjeneste (NSSM); eldre installasjoner har
# en oppstartsoppgave. Vi handterer begge.
$wasRunning = $false
$svc = Get-Service -Name 'NimayServer' -ErrorAction SilentlyContinue
if ($svc) {
    if ($svc.Status -eq 'Running') {
        $wasRunning = $true
        Log "stopper tjenesten NimayServer"
        & sc.exe stop NimayServer | Out-Null
        for ($i = 0; $i -lt 20 -and (Get-Service NimayServer).Status -ne 'Stopped'; $i++) { Start-Sleep -Seconds 1 }
    }
} else {
    $running = Get-CimInstance Win32_Process -Filter "Name='python.exe'" |
        Where-Object { $_.CommandLine -like '*voice_server*' }
    if ($running) {
        $wasRunning = $true
        Log "stopper kjorende tjener for a bytte filer"
        schtasks /End /TN "Nimay Server" 2>&1 | Out-Null
        $running | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
        Start-Sleep -Seconds 3
    }
}

# Overskriv filene i stedet for a flytte hele mappen. Da beholdes voices/
# (kontoer, PIN-koder, stemmeprofiler) uten at vi ma kopiere noe tilbake, og
# vi unngar fil-las fra en kjorende prosess.
New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null
robocopy $staging $InstallDir /E /NFL /NDL /NJH /NJS /NP | Out-Null
$rc = $LASTEXITCODE
if ($rc -ge 8) {
    Log "robocopy feilet (kode $rc) - beholder gammel versjon"
    exit 1
}
Remove-Item $staging -Recurse -Force -ErrorAction SilentlyContinue

Set-Content -Path $VersionFile -Value $latest -Encoding ascii
Log "oppdatert til $latest (beholdt voices/)"

if ($Restart -or $wasRunning) {
    Log "starter tjeneren igjen"
    if (Get-Service -Name 'NimayServer' -ErrorAction SilentlyContinue) {
        & sc.exe start NimayServer | Out-Null
    } else {
        schtasks /Run /TN "Nimay Server" 2>&1 | Out-Null
    }
    Log "tjeneren er startet (modellen bruker ca. 90 s pa a laste)"
}

Log "ferdig"
