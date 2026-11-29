# Lager en fersk paringskode og viser QR-bildet - uten a restarte tjeneren.
#
#   tools\pair-now.ps1 -Pin 2643
#
# Koden er gyldig i 5 minutter og kan brukes én gang. Skann den i Nimay-appen
# (Innstillinger -> Avansert -> Pare med QR-kode).

param(
    [Parameter(Mandatory = $true)][string]$Pin,
    [string]$Navn = "eier",
    [string]$Base = "http://127.0.0.1:8088"
)

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot

function Post($url, $body, $token) {
    $headers = @{}
    if ($token) { $headers.Authorization = "Bearer $token" }
    Invoke-RestMethod -Uri $url -Method POST -Headers $headers -ContentType 'application/json' `
        -Body ($body | ConvertTo-Json -Compress) -TimeoutSec 30
}

Write-Host "Logger inn som $Navn ..."
try {
    $login = Post "$Base/api/login" @{ navn = $Navn; pin = $Pin }
} catch {
    Write-Host "Innlogging feilet. Sjekk PIN-en (den kan være rotert med tools\rotate_pins.py)."
    exit 1
}

Write-Host "Lager paringskode ..."
$pair = Post "$Base/api/pair/start" @{} $login.token

$dir = Join-Path $Root 'voices'
New-Item -ItemType Directory -Force -Path $dir | Out-Null
$bytes = [Convert]::FromBase64String($pair.qr_png_base64)
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$copy = Join-Path $dir "pair-$stamp.png"
[IO.File]::WriteAllBytes($copy, $bytes)
# pair.png kan være apen i en bildeviser - da hopper vi over den
try { [IO.File]::WriteAllBytes((Join-Path $dir 'pair.png'), $bytes) } catch { }

Write-Host ""
Write-Host "  =============================================="
Write-Host ("   PARINGSKODE: {0}" -f $pair.kode)
Write-Host ("   gyldig i {0} minutter, kan brukes én gang" -f [int]($pair.utloper_s / 60))
Write-Host ("   LAN:         {0}" -f $pair.adresser.lan)
Write-Host ("   Tailscale:   {0}" -f $pair.adresser.tailscale)
Write-Host ("   MagicDNS:    {0}" -f $pair.adresser.magicdns)
Write-Host ("   QR-bilde:    {0}" -f $copy)
Write-Host "  =============================================="
Write-Host ""
Write-Host "Apner QR-bildet ..."
Start-Process $copy
