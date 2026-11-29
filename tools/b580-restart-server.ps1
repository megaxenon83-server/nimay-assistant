# Rydder bort gjenglemte benchmark-prosesser og starter Nimay-tjeneren pa nytt.
$ErrorActionPreference = 'Continue'

Write-Output "=== for ==="
Get-CimInstance Win32_Process |
    Where-Object { $_.Name -match 'llama|zonos|python' } |
    Select-Object ProcessId, Name |
    Format-Table -AutoSize

# Gjenglemte benchmark-servere fra tidligere agentjobber. Nimay-tjeneren
# (python -m nimay.voice_server) skal fa sta, den starter vi pa nytt uansett.
Get-CimInstance Win32_Process |
    Where-Object { $_.Name -match 'llama-server|llama-cli|llama-bench' } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue; "stoppet $($_.ProcessId) $($_.Name)" }

Get-CimInstance Win32_Process |
    Where-Object { $_.Name -eq 'python.exe' -and $_.CommandLine -like '*voice_server*' } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue; "stoppet gammel tjener $($_.ProcessId)" }

Start-Sleep -Seconds 4

Write-Output "=== VRAM etter opprydding ==="
$total = (Get-Counter '\GPU Adapter Memory(*)\Dedicated Usage' -ErrorAction SilentlyContinue).CounterSamples |
    Measure-Object -Property CookedValue -Sum
if ($total) { "brukt: {0:N0} MB" -f ($total.Sum / 1MB) }

Write-Output "=== starter tjener ==="
schtasks /Run /TN "Nimay Server" 2>&1 | Out-Null
Start-Sleep -Seconds 3
Write-Output "startet"
