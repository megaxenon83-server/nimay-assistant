param([string]$Mode = 'gpu', [string]$Tag = 'q8-gpu', [int]$Seed = 42, [string]$Texts = 'texts-no.tsv', [string]$Steps = '')
$ErrorActionPreference = 'Continue'
$root = 'F:\nimay\voxcpm-gguf'
$exe = "$root\build-vulkan\bin\voxcpm2-bench.exe"
$base = "$root\models\VoxCPM2-BaseLM-Q8_0.gguf"
$ac = "$root\models\VoxCPM2-Acoustic-F16.gguf"
$texts = "$root\tools\$Texts"
$out = "$root\out\$Tag"
New-Item -ItemType Directory -Force $out | Out-Null
New-Item -ItemType Directory -Force "$root\logs" | Out-Null
$stdout = "$root\logs\bench-$Tag.out.log"
$stderr = "$root\logs\bench-$Tag.err.log"
if (Test-Path $stdout) { Remove-Item $stdout -Force }
if (Test-Path $stderr) { Remove-Item $stderr -Force }

$argList = @($base, $ac, $texts, $out, '--seed', "$Seed")
if ($Steps -ne '') { $argList += @('--steps', $Steps) }
if ($Mode -eq 'cpu') { $argList += '--cpu' }

$sw = [Diagnostics.Stopwatch]::StartNew()
$p = Start-Process -FilePath $exe -ArgumentList $argList -PassThru -NoNewWindow `
    -RedirectStandardOutput $stdout -RedirectStandardError $stderr
$procId = $p.Id
"pid=$procId mode=$Mode tag=$Tag seed=$Seed texts=$Texts out=$out" | Out-File "$root\logs\bench-$Tag.meta.txt" -Encoding UTF8

$rows = @()
while (-not $p.HasExited) {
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
        foreach ($x in $e) {
            $u = [double]$x.UtilizationPercentage
            if ($u -gt $gpu) { $gpu = $u }
        }
    } catch {}
    $ram = 0.0
    try { $ram = (Get-Process -Id $procId -ErrorAction Stop).WorkingSet64 } catch {}
    $other = 0.0
    try {
        $allGpu = Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUProcessMemory -ErrorAction Stop
        $other = (($allGpu | Measure-Object DedicatedUsage -Sum).Sum - $vram) / 1MB
    } catch {}
    $rows += [pscustomobject]@{
        t            = [DateTime]::UtcNow.ToString('o')
        vram_mb      = [Math]::Round($vram / 1MB, 1)
        gpu_other_mb = [Math]::Round($other, 1)
        gpu_pct      = [Math]::Round($gpu, 1)
        ram_mb       = [Math]::Round($ram / 1MB, 1)
    }
    Start-Sleep -Milliseconds 500
}
$sw.Stop()

$rows | Export-Csv "$root\logs\bench-$Tag.samples.csv" -NoTypeInformation -Encoding UTF8

$vrams = @($rows | ForEach-Object { $_.vram_mb })
$gpus = @($rows | ForEach-Object { $_.gpu_pct })
$rams = @($rows | ForEach-Object { $_.ram_mb })
$others = @($rows | ForEach-Object { $_.gpu_other_mb })
$summary = [pscustomobject]@{
    tag              = $Tag
    mode             = $Mode
    seed             = $Seed
    texts            = $Texts
    wall_s           = [Math]::Round($sw.Elapsed.TotalSeconds, 1)
    samples          = $rows.Count
    vram_max_mb      = ($vrams | Measure-Object -Maximum).Maximum
    vram_avg_mb      = [Math]::Round(($vrams | Measure-Object -Average).Average, 1)
    gpu_pct_max      = ($gpus | Measure-Object -Maximum).Maximum
    gpu_pct_avg      = [Math]::Round(($gpus | Measure-Object -Average).Average, 1)
    gpu_other_max_mb = ($others | Measure-Object -Maximum).Maximum
    gpu_other_avg_mb = [Math]::Round(($others | Measure-Object -Average).Average, 1)
    ram_max_mb       = ($rams | Measure-Object -Maximum).Maximum
    ram_avg_mb       = [Math]::Round(($rams | Measure-Object -Average).Average, 1)
}
$summary | ConvertTo-Json | Out-File "$root\logs\bench-$Tag.summary.json" -Encoding UTF8
Write-Output "=== summary $Tag ==="
$summary | ConvertTo-Json
Write-Output "=== stdout ==="
Get-Content $stdout -ErrorAction SilentlyContinue
Write-Output "BENCH-DONE"
