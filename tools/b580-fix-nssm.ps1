# Retter tjenesten: kjorer python direkte, ikke gjennom en .cmd (som henger pa Ctrl+Break)
$ErrorActionPreference = 'Continue'
$nssm = 'F:\nimay\tools\nssm.exe'
$sc = Join-Path $env:WINDIR 'System32\sc.exe'

Write-Output "=== stopper ==="
& $sc stop NimayServer 2>&1 | Out-Null
Start-Sleep -Seconds 4
Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*voice_server*' -or $_.Name -eq 'cmd.exe' -and $_.CommandLine -like '*start-server*' } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }

Write-Output "=== setter opp python direkte ==="
& $nssm set NimayServer Application 'F:\nimay\envs\voice\Scripts\python.exe' 2>&1 | Out-Null
& $nssm set NimayServer AppParameters '-m nimay.voice_server --port 8088 --device xpu --preload' 2>&1 | Out-Null
& $nssm set NimayServer AppDirectory 'F:\nimay\app' 2>&1 | Out-Null
& $nssm set NimayServer AppEnvironmentExtra 'HF_HOME=F:\nimay\hf' 'PYTHONPATH=F:\nimay\app' 'PYTHONIOENCODING=utf-8' 'HF_HUB_DISABLE_SYMLINKS_WARNING=1' 2>&1 | Out-Null
& $nssm set NimayServer AppStopMethodConsole 12000 2>&1 | Out-Null
& $nssm set NimayServer AppExit Default Restart 2>&1 | Out-Null
& $nssm set NimayServer AppRestartDelay 5000 2>&1 | Out-Null

Write-Output "=== konfigurasjon ==="
& $nssm get NimayServer Application
& $nssm get NimayServer AppParameters

Write-Output "=== starter ==="
& $sc start NimayServer 2>&1 | Select-Object -First 2
Start-Sleep -Seconds 8
& $sc query NimayServer 2>&1 | Select-String -Pattern 'STATE' | ForEach-Object { $_.Line.Trim() }
Write-Output "=== lytter 8088? ==="
(Get-NetTCPConnection -LocalPort 8088 -State Listen -ErrorAction SilentlyContinue | Measure-Object).Count
