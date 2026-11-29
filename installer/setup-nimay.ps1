# Nimay Server - forstegangsoppsett
#
# Kjor dette én gang. Det sjekker maskinvaren, lager et Python-miljo, installerer
# avhengighetene og laster ned stemmemodellen. Etterpa starter NimayServer.cmd
# tjeneren, og du får en QR-kode du kan skanne med telefonen.
#
# Alt skjer lokalt. Ingen konto, ingen sky, ingen API-nokler.

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$env:NIMAY_HOME = $Root
$LogDir = Join-Path $Root 'log'
New-Item -ItemType Directory -Force -Path $LogDir, (Join-Path $Root 'envs'), (Join-Path $Root 'voices') | Out-Null
$Log = Join-Path $LogDir 'setup.log'

function Say($msg) { Write-Host $msg; Add-Content -Path $Log -Value ("[{0}] {1}" -f (Get-Date -Format 'HH:mm:ss'), $msg) }

Say "=== Nimay Server - oppsett ==="
Say "Mappe: $Root"

# --- 1. Maskinvare ---
Say ""
Say "1/4  Sjekker maskinvaren ..."
$gpu = Get-CimInstance Win32_VideoController | Where-Object { $_.Name -match 'Arc|NVIDIA|Radeon' } | Select-Object -First 1
if ($gpu) {
    $vram = if ($gpu.Name -match 'Arc') { '12 GB (B580)' } else { 'se Windows-innstillinger' }
    Say "     GPU: $($gpu.Name) - $vram"
} else {
    Say "     ADVARSEL: fant ingen dedikert GPU. Talesyntesen blir svart treg (CPU)."
}
$ram = [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB, 0)
Say "     RAM: $ram GB"
if ($ram -lt 16) { Say "     ADVARSEL: under 16 GB RAM gir darlig ytelse." }

# --- 2. Python ---
Say ""
Say "2/4  Sjekker Python ..."
$py = $null
foreach ($cand in @("$Root\python\python.exe", "C:\Python311\python.exe")) {
    if (Test-Path $cand) { $py = $cand; break }
}
if (-not $py) {
    $cmd = Get-Command python -ErrorAction SilentlyContinue
    if ($cmd) { $py = $cmd.Source }
}
if (-not $py) {
    Say "     Python 3.11 mangler."
    Say "     Last ned fra https://www.python.org/downloads/release/python-3119/ og kjor dette skriptet igjen."
    Say "     Husk a krysse av for 'Add python.exe to PATH'."
    exit 1
}
$ver = & $py --version 2>&1
Say "     $ver ($py)"
if ($ver -notmatch '3\.1[1-3]') {
    Say "     ADVARSEL: Nimay er testet med Python 3.11-3.13."
}

# --- 3. Miljo og avhengigheter ---
Say ""
Say "3/4  Installerer avhengigheter (forste gang tar 10-20 minutter, ca. 3 GB) ..."
$venv = Join-Path $Root 'envs\voice'
$vpy = Join-Path $venv 'Scripts\python.exe'
if (-not (Test-Path $vpy)) {
    Say "     Lager Python-miljo ..."
    & $py -m venv $venv
}
Say "     Oppgraderer pip ..."
& $vpy -m pip install --disable-pip-version-check --quiet --upgrade pip wheel setuptools 2>&1 | Tee-Object -FilePath $Log -Append
Say "     Installerer PyTorch (CUDA 12.8) ..."
& $vpy -m pip install --disable-pip-version-check --no-input torch torchaudio --index-url https://download.pytorch.org/whl/cu128 2>&1 | Tee-Object -FilePath $Log -Append
Say "     Installerer Nimay-pakkene ..."
& $vpy -m pip install --disable-pip-version-check --no-input voxcpm soundfile numpy psutil faster-whisper piper-tts qrcode pillow opencv-python-headless fastapi uvicorn requests 2>&1 | Tee-Object -FilePath $Log -Append

# --- 4. Modeller ---
Say ""
Say "4/4  Laster ned stemmemodellen VoxCPM2 (ca. 9,5 GB) ..."
$env:HF_HOME = Join-Path $Root 'models'
$env:HF_HUB_DISABLE_SYMLINKS_WARNING = '1'
& $vpy -c "from voxcpm import VoxCPM; m = VoxCPM.from_pretrained('openbmb/VoxCPM2', load_denoiser=False); print('     modell klar,', int(m.tts_model.sample_rate), 'Hz')" 2>&1 | Tee-Object -FilePath $Log -Append

Say ""
Say "=== FERDIG ==="
Say "Start NimayServer.cmd. Forste oppstart laster modellen inn i minnet (15-20 s),"
Say "deretter vises en QR-kode du skanner med Nimay-appen pa telefonen."
