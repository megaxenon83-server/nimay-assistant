# Sjekker om Ollama kjorer pa B580 og om den holder VRAM
$ErrorActionPreference = 'Continue'
Write-Output "=== ollama ps ==="
try { & "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" ps 2>&1 | Select-Object -First 5 } catch { "ollama ikke tilgjengelig" }
Write-Output "=== port 11434 ==="
(Get-NetTCPConnection -LocalPort 11434 -State Listen -ErrorAction SilentlyContinue | Measure-Object).Count
Write-Output "=== GPU-bruk per prosess (topp 5) ==="
$gpu = Get-Counter '\GPU Process Memory(*)\Dedicated Usage' -ErrorAction SilentlyContinue
if ($gpu) {
    $gpu.CounterSamples | Where-Object { $_.CookedValue -gt 100MB } |
        Sort-Object CookedValue -Descending | Select-Object -First 5 |
        ForEach-Object { "{0,6:N0} MB  {1}" -f ($_.CookedValue / 1MB), $_.InstanceName }
}
Write-Output "=== ollama-prosesser ==="
Get-CimInstance Win32_Process | Where-Object { $_.Name -match 'ollama' } | Select-Object ProcessId, Name | Format-Table -AutoSize
