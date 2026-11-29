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
Log "laster ned $($asset.name) ($([math]::Round($asset.size / 1MB, 1)) MB)"
Invoke-WebRequest -Uri $asset.browser_download_url -OutFile $tmp -Headers $headers -TimeoutSec 600

# Tjeneren kjorer fra samme mappe. Den ma stoppes for vi bytter ut filene,
# ellers er filene last og Move-Item feiler.
$wasRunning = $false
$running = Get-CimInstance Win32_Process -Filter "Name='python.exe'" |
    Where-Object { $_.CommandLine -like '*voice_server*' }
if ($running) {
    $wasRunning = $true
    Log "stopper kjorende tjener for a bytte filer"
    schtasks /End /TN "Nimay Server" 2>&1 | Out-Null
    $running | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
    Start-Sleep -Seconds 3
}

$backup = "$InstallDir.bak"
if (Test-Path $backup) { Remove-Item $backup -Recurse -Force -ErrorAction SilentlyContinue }
if (Test-Path $InstallDir) { Move-Item $InstallDir $backup }

New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null
Expand-Archive -Path $tmp -DestinationPath $InstallDir -Force
Remove-Item $tmp -Force
Set-Content -Path $VersionFile -Value $latest -Encoding ascii
Log "oppdatert til $latest"

if ($Restart -or $wasRunning) {
    Log "starter tjeneren igjen"
    schtasks /Run /TN "Nimay Server" 2>&1 | Out-Null
    Log "tjeneren er startet (modellen bruker ca. 90 s pa a laste)"
}

Log "ferdig"
