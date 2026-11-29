# Henter feilmeldingen fra tjenesteloggen
$ErrorActionPreference = 'Continue'
Write-Output "=== server.out.log (siste 40 linjer) ==="
Get-Content 'F:\nimay\app\server.out.log' -Tail 40 -ErrorAction SilentlyContinue
