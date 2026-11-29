# Retter pywin32-registrering og prover tjenesten igjen
$ErrorActionPreference = 'Continue'
$py = 'F:\nimay\envs\voice\Scripts\python.exe'
$sc = Join-Path $env:WINDIR 'System32\sc.exe'

Write-Output "=== pywin32_postinstall ==="
& $py -m pywin32_postinstall -install 2>&1 | Select-Object -Last 6

Write-Output "=== pythonservice.exe finnes? ==="
Get-ChildItem 'F:\nimay\envs\voice' -Filter 'pythonservice.exe' -ErrorAction SilentlyContinue | Select-Object FullName, Length
Get-ChildItem 'F:\nimay\envs\voice\Lib\site-packages\win32' -Filter 'PythonService.exe' -ErrorAction SilentlyContinue | Select-Object FullName, Length

Write-Output "=== restart av tjenesten ==="
& $sc stop NimayServer 2>&1 | Out-Null
Start-Sleep -Seconds 2
& $sc start NimayServer 2>&1 | Select-Object -First 4
Start-Sleep -Seconds 5
& $sc query NimayServer 2>&1 | Select-String -Pattern 'STATE' | ForEach-Object { $_.Line.Trim() }
Write-Output "=== service.log ==="
if (Test-Path F:\nimay\app\service.log) { Get-Content F:\nimay\app\service.log -Tail 6 } else { "finnes ikke enna" }
