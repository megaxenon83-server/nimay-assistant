# Diagnose for Nimay-tjenesten
$ErrorActionPreference = 'Continue'
$py = 'F:\nimay\envs\voice\Scripts\python.exe'
$sc = Join-Path $env:WINDIR 'System32\sc.exe'

Write-Output "=== tjenestens binærstig ==="
(Get-CimInstance Win32_Service -Filter "Name='NimayServer'" | Select-Object -ExpandProperty PathName)
Write-Output "=== service.log ==="
if (Test-Path F:\nimay\app\service.log) { Get-Content F:\nimay\app\service.log -Tail 10 } else { "finnes ikke" }
Write-Output "=== server.out.log ==="
if (Test-Path F:\nimay\app\server.out.log) { Get-Content F:\nimay\app\server.out.log -Tail 10 } else { "finnes ikke" }
Write-Output "=== pywin32 ==="
& $py -c "import win32serviceutil, servicemanager; print('pywin32 ok')" 2>&1
Write-Output "=== prover debug-modus i 8 s ==="
$p = Start-Process -FilePath $py -ArgumentList 'F:\nimay\service\nimay_service.py', 'debug' -PassThru -WindowStyle Hidden `
    -RedirectStandardOutput "$env:TEMP\svc-debug.out" -RedirectStandardError "$env:TEMP\svc-debug.err"
Start-Sleep -Seconds 8
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue }
Write-Output "--- stdout ---"
Get-Content "$env:TEMP\svc-debug.out" -Tail 8 -ErrorAction SilentlyContinue
Write-Output "--- stderr ---"
Get-Content "$env:TEMP\svc-debug.err" -Tail 12 -ErrorAction SilentlyContinue
