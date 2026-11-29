# Hvem holder VRAM pa B580? Og hva kjorer?
$ErrorActionPreference = 'Continue'
Write-Output "=== prosesser som bruker GPU ==="
$gpu = Get-Counter '\GPU Process Memory(*)\Dedicated Usage' -ErrorAction SilentlyContinue
if ($gpu) {
    $rows = $gpu.CounterSamples | Where-Object { $_.CookedValue -gt 50MB } |
        Sort-Object CookedValue -Descending |
        Select-Object -First 12 @{n = 'MB'; e = { [math]::Round($_.CookedValue / 1MB, 0) } }, InstanceName
    $rows | Format-Table -AutoSize
}
Write-Output "=== python/llama-prosesser ==="
Get-CimInstance Win32_Process |
    Where-Object { $_.Name -match 'python|llama|zonos|ollama' } |
    Select-Object ProcessId, Name, @{n = 'cmd'; e = { $_.CommandLine.Substring(0, [Math]::Min(100, $_.CommandLine.Length)) } } |
    Format-Table -AutoSize
Write-Output "=== total dedikert GPU-bruk ==="
$total = (Get-Counter '\GPU Adapter Memory(*)\Dedicated Usage' -ErrorAction SilentlyContinue).CounterSamples |
    Measure-Object -Property CookedValue -Sum
if ($total) { "sum: {0:N0} MB" -f ($total.Sum / 1MB) }
