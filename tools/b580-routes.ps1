# Sjekker at den kjorende koden pa B580 har de riktige rutene
$ErrorActionPreference = 'Continue'
$f = 'F:\nimay\app\nimay\voice_server.py'
Write-Output "=== ruter i filen ==="
Select-String -Path $f -Pattern '@app\.(get|post|delete)\("([^"]+)"\)' |
    ForEach-Object { $_.Line.Trim() } | Select-Object -First 30
Write-Output "=== handleliste_add ==="
Select-String -Path $f -Pattern 'def handleliste_add|def preview|def filler' |
    ForEach-Object { $_.LineNumber.ToString() + ': ' + $_.Line.Trim() }
Write-Output "=== siste oppstartstid ==="
(Get-Service NimayServer).Status
Get-Process python -ErrorAction SilentlyContinue | Select-Object Id, StartTime | Format-Table -AutoSize
