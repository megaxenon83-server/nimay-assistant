# Rydder alt som holder VRAM og starter tjenesten rent
$ErrorActionPreference = 'Continue'
$sc = Join-Path $env:WINDIR 'System32\sc.exe'

& $sc stop NimayServer 2>&1 | Out-Null
Start-Sleep -Seconds 5

Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*voice_server*' } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'python.exe' -and $_.CommandLine -like '*nimay*' } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
Start-Sleep -Seconds 5

Write-Output "=== GPU-bruk per prosess ==="
$gpu = Get-Counter '\GPU Process Memory(*)\Dedicated Usage' -ErrorAction SilentlyContinue
if ($gpu) {
    $gpu.CounterSamples | Where-Object { $_.CookedValue -gt 80MB } |
        Sort-Object CookedValue -Descending | Select-Object -First 6 |
        ForEach-Object { "{0,6:N0} MB  {1}" -f ($_.CookedValue / 1MB), $_.InstanceName }
}
$total = (Get-Counter '\GPU Adapter Memory(*)\Dedicated Usage' -ErrorAction SilentlyContinue).CounterSamples |
    Measure-Object -Property CookedValue -Sum
if ($total) { "totalt: {0:N0} MB" -f ($total.Sum / 1MB) }

Write-Output "=== prosesser igjen ==="
Get-CimInstance Win32_Process | Where-Object { $_.Name -match 'python|ollama' } |
    Select-Object ProcessId, Name | Format-Table -AutoSize

Write-Output "=== starter tjenesten ==="
& $sc start NimayServer 2>&1 | Out-Null
Start-Sleep -Seconds 5
& $sc query NimayServer 2>&1 | Select-String -Pattern 'STATE' | ForEach-Object { $_.Line.Trim() }
