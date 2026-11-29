# Restarter Nimay-tjeneren pa B580 slik at auth.json leses pa nytt.
$ErrorActionPreference = 'Continue'
schtasks /End /TN "Nimay Server" 2>&1 | Out-Null
Get-CimInstance Win32_Process |
    Where-Object { $_.Name -eq 'python.exe' -and $_.CommandLine -like '*voice_server*' } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
Start-Sleep -Seconds 3
schtasks /Run /TN "Nimay Server" 2>&1 | Out-Null
Write-Output "restartet - modellen bruker ca. 90 s pa a laste pa XPU"
