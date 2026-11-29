# Installerer Nimay som ekte Windows-tjeneste pa B580.
# Erstatter oppstartsoppgaven og watchdogen.
$ErrorActionPreference = 'Continue'
$py = 'F:\nimay\envs\voice\Scripts\python.exe'
$svc = 'F:\nimay\service\nimay_service.py'

Write-Output "=== 1. pywin32 ==="
& $py -m pip install --disable-pip-version-check --no-input pywin32 2>&1 | Select-Object -Last 2

Write-Output "=== 2. stopper gamle ordninger ==="
schtasks /End /TN "Nimay Server" 2>&1 | Out-Null
schtasks /Delete /TN "Nimay Server" /F 2>&1 | Out-Null
schtasks /Delete /TN "Nimay Watchdog" /F 2>&1 | Out-Null
Get-CimInstance Win32_Process |
    Where-Object { $_.Name -eq 'python.exe' -and $_.CommandLine -like '*voice_server*' } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
Start-Sleep -Seconds 3

Write-Output "=== 3. fjerner gammel tjeneste hvis den finnes ==="
& (Join-Path $env:WINDIR 'System32\sc.exe') stop NimayServer 2>&1 | Out-Null
& (Join-Path $env:WINDIR 'System32\sc.exe') delete NimayServer 2>&1 | Out-Null
Start-Sleep -Seconds 2

Write-Output "=== 4. installerer tjenesten ==="
& $py $svc --startup auto install 2>&1 | Select-Object -Last 3
& (Join-Path $env:WINDIR 'System32\sc.exe') description NimayServer "Lokal norsk AI-assistent. Stemmetjener paa port 8088." 2>&1 | Out-Null

Write-Output "=== 5. automatisk gjenoppstart ved krasj ==="
& (Join-Path $env:WINDIR 'System32\sc.exe') failure NimayServer reset= 86400 actions= restart/5000/restart/10000/restart/30000 2>&1 | Out-Null

Write-Output "=== 6. starter ==="
& (Join-Path $env:WINDIR 'System32\sc.exe') start NimayServer 2>&1 | Select-Object -First 3
Start-Sleep -Seconds 3
& (Join-Path $env:WINDIR 'System32\sc.exe') query NimayServer 2>&1 | Select-String -Pattern 'STATE|SERVICE_NAME' | ForEach-Object { $_.Line.Trim() }
