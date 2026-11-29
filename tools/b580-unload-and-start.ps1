# Losser alle Ollama-modeller (frigjor VRAM) og starter Nimay-tjenesten
$ErrorActionPreference = 'Continue'
$ollama = 'C:\Users\Megaxenon\AppData\Local\Programs\Ollama\ollama.exe'
$sc = Join-Path $env:WINDIR 'System32\sc.exe'

Write-Output "=== laster av alle modeller ==="
try {
    $ps = Invoke-RestMethod 'http://127.0.0.1:11434/api/ps' -TimeoutSec 10
    foreach ($m in $ps.models) {
        $body = @{ model = $m.name; keep_alive = 0; prompt = '' } | ConvertTo-Json
        Invoke-RestMethod 'http://127.0.0.1:11434/api/generate' -Method POST -ContentType 'application/json' -Body $body -TimeoutSec 60 | Out-Null
        Write-Output ("losset {0}" -f $m.name)
    }
} catch { Write-Output "kunne ikke losse: $($_.Exception.Message)" }
Start-Sleep -Seconds 4

Write-Output "=== VRAM etter lossing ==="
$total = (Get-Counter '\GPU Adapter Memory(*)\Dedicated Usage' -ErrorAction SilentlyContinue).CounterSamples |
    Measure-Object -Property CookedValue -Sum
if ($total) { "brukt: {0:N0} MB" -f ($total.Sum / 1MB) }

Write-Output "=== starter tjenesten ==="
& $sc stop NimayServer 2>&1 | Out-Null
Start-Sleep -Seconds 3
Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*voice_server*' } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
& $sc start NimayServer 2>&1 | Out-Null
Write-Output "startet"
