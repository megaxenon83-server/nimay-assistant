$root = 'F:\nimay\voxcpm-gguf'
$py = 'F:\nimay\envs\voice\Scripts\python.exe'
$stdout = "$root\logs\pt-orig.out.log"
$stderr = "$root\logs\pt-orig.err.log"
if (Test-Path $stdout) { Remove-Item $stdout -Force }
if (Test-Path $stderr) { Remove-Item $stderr -Force }

$sw = [Diagnostics.Stopwatch]::StartNew()
$p = Start-Process -FilePath $py -ArgumentList @("$root\tools\pt_orig.py") -PassThru -NoNewWindow `
    -RedirectStandardOutput $stdout -RedirectStandardError $stderr
$procId = $p.Id
$rows = @()
while (-not $p.HasExited) {
    # venv python.exe may be re-exec'd, so track the largest python process instead of the returned pid
    $pyProc = Get-Process -Name python -ErrorAction SilentlyContinue | Sort-Object WorkingSet64 -Descending | Select-Object -First 1
    if ($null -eq $pyProc) { Start-Sleep -Milliseconds 500; continue }
    $procId = $pyProc.Id
    $vram = 0.0
    $gpu = 0.0
    try {
        $m = Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUProcessMemory -ErrorAction Stop |
            Where-Object { $_.Name -like "*pid_$procId*" }
        foreach ($x in $m) { $vram += [double]$x.DedicatedUsage }
    } catch {}
    try {
        $e = Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine -ErrorAction Stop |
            Where-Object { $_.Name -like "*pid_$procId*" }
        foreach ($x in $e) { $u = [double]$x.UtilizationPercentage; if ($u -gt $gpu) { $gpu = $u } }
    } catch {}
    $ram = [Math]::Round($pyProc.WorkingSet64 / 1MB, 1)
    $rows += [pscustomobject]@{ vram_mb = [Math]::Round($vram / 1MB, 1); gpu_pct = $gpu; ram_mb = $ram }
    Start-Sleep -Milliseconds 500
}
$sw.Stop()
$summary = [pscustomobject]@{
    wall_s      = [Math]::Round($sw.Elapsed.TotalSeconds, 1)
    samples     = $rows.Count
    vram_max_mb = ($rows | ForEach-Object { $_.vram_mb } | Measure-Object -Maximum).Maximum
    vram_avg_mb = [Math]::Round(($rows | ForEach-Object { $_.vram_mb } | Measure-Object -Average).Average, 1)
    gpu_pct_avg = [Math]::Round(($rows | ForEach-Object { $_.gpu_pct } | Measure-Object -Average).Average, 1)
    ram_max_mb  = ($rows | ForEach-Object { $_.ram_mb } | Measure-Object -Maximum).Maximum
}
$summary | ConvertTo-Json | Out-File "$root\logs\pt-orig.summary.json" -Encoding UTF8
Write-Output "=== summary ==="
$summary | ConvertTo-Json
Write-Output "=== stdout ==="
Get-Content $stdout -ErrorAction SilentlyContinue
Write-Output "=== stderr tail ==="
Get-Content $stderr -Tail 5 -ErrorAction SilentlyContinue
Write-Output "PT-ORIG-DONE"
