# Testkjoring av Nimay-oppdateringen pa B580
$ErrorActionPreference = 'Continue'
New-Item -ItemType Directory -Force -Path F:\nimay\app, F:\nimay\tools | Out-Null
if (-not (Test-Path F:\nimay\app\version.txt)) {
    Set-Content -Path F:\nimay\app\version.txt -Value '0.0.0' -Encoding ascii
}
Write-Output "[b580-update] installert versjon for kjoring: $(Get-Content F:\nimay\app\version.txt -Raw)"
& powershell.exe -NoProfile -ExecutionPolicy Bypass -File F:\nimay\tools\update-from-github.ps1 -InstallDir F:\nimay\app
Write-Output "[b580-update] versjon etter kjoring: $(Get-Content F:\nimay\app\version.txt -Raw)"
Get-ChildItem F:\nimay\app | Select-Object -First 6 Name
