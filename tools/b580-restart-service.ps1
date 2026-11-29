# Kopierer fersk tjenerekode til B580 og restarter tjenesten
$ErrorActionPreference = 'Continue'
$sc = Join-Path $env:WINDIR 'System32\sc.exe'
Write-Output "=== stopper tjenesten ==="
& $sc stop NimayServer 2>&1 | Select-Object -First 2
for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep -Seconds 1
    if ((Get-Service NimayServer -ErrorAction SilentlyContinue).Status -eq 'Stopped') { break }
}
Write-Output ("status: {0}" -f (Get-Service NimayServer -ErrorAction SilentlyContinue).Status)

Write-Output "=== rydder prosesser ==="
Get-CimInstance Win32_Process |
    Where-Object { $_.CommandLine -like '*voice_server*' } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
Start-Sleep -Seconds 3

Write-Output "=== starter tjenesten ==="
& $sc start NimayServer 2>&1 | Select-Object -First 2
Start-Sleep -Seconds 5
Write-Output ("status: {0}" -f (Get-Service NimayServer -ErrorAction SilentlyContinue).Status)
