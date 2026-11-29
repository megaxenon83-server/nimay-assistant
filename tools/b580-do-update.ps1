# Oppdaterer Nimay pa B580 til nyeste release
$ErrorActionPreference = 'Continue'
& 'F:\nimay\tools\update-from-github.ps1' -InstallDir 'F:\nimay\app' -Restart
Write-Output "=== versjon ==="
Get-Content 'F:\nimay\app\version.txt' -Raw
Write-Output "=== logg ==="
Get-Content 'F:\nimay\app\update.log' -Tail 6 -ErrorAction SilentlyContinue
