# Bygger Windows-installatoren for Nimay Server.
#
#   installer\build-installer.ps1
#
# Krever Inno Setup 6:  winget install -e --id JRSoftware.InnoSetup
# Resultat: dist\Nimay-Server-<versjon>-setup.exe
#
# Installatoren inneholder koden, ikke modellene. Forste kjoring av
# "Sett opp Nimay" laster ned PyTorch og VoxCPM2 (~13 GB).

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$Stage = Join-Path $Root '.stage'
$Dist = Join-Path $Root 'dist'

Write-Host "=== Nimay installer ==="
$Iscc = @(
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
    "$env:ProgramFiles\Inno Setup 6\ISCC.exe",
    "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
) | Where-Object { Test-Path $_ } | Select-Object -First 1

if (-not $Iscc) {
    Write-Host "Inno Setup 6 mangler. Installer med:"
    Write-Host "  winget install -e --id JRSoftware.InnoSetup"
    exit 1
}
Write-Host "ISCC: $Iscc"

# 1. Rydd og staged filer (bare det som skal med)
if (Test-Path $Stage) { Remove-Item $Stage -Recurse -Force }
New-Item -ItemType Directory -Force -Path $Stage, $Dist | Out-Null

Write-Host "Stager filer ..."
robocopy (Join-Path $Root 'nimay') (Join-Path $Stage 'nimay') /E /NFL /NDL /NJH /NJS /XD __pycache__ | Out-Null
robocopy (Join-Path $Root 'installer') (Join-Path $Stage 'installer') /E /NFL /NDL /NJH /NJS | Out-Null
robocopy (Join-Path $Root 'docs\design') (Join-Path $Stage 'docs\design') /E /NFL /NDL /NJH /NJS | Out-Null
foreach ($f in @('README.md')) {
    $src = Join-Path $Root $f
    if (Test-Path $src) { Copy-Item $src (Join-Path $Stage $f) }
}
# fjern byggeskriptet fra pakken - det trengs ikke pa brukerens maskin
Remove-Item (Join-Path $Stage 'installer\build-installer.ps1') -ErrorAction SilentlyContinue

$sizeMb = [math]::Round(((Get-ChildItem $Stage -Recurse -File | Measure-Object Length -Sum).Sum / 1MB), 1)
Write-Host "Staget: $sizeMb MB"

# 2. Bygg
Write-Host "Bygger installer ..."
& $Iscc "/DSourceDir=$Stage" (Join-Path $PSScriptRoot 'nimay.iss')
if ($LASTEXITCODE -ne 0) { throw "ISCC feilet med kode $LASTEXITCODE" }

Get-ChildItem $Dist -Filter '*.exe' | Select-Object Name, @{n = 'MB'; e = { [math]::Round($_.Length / 1MB, 1) } } | Format-Table -AutoSize
Write-Host "Ferdig. Installatoren ligger i $Dist"
