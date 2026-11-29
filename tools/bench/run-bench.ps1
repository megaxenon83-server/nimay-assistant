param(
    [string]$Only = '',
    [int]$Port = 8091,
    [int]$Ctx = 8192
)
$ProgressPreference = 'SilentlyContinue'
$ErrorActionPreference = 'Continue'
$bin   = 'F:\nimay\bin\sycl'
$bench = 'F:\nimay\bench'
$out   = 'F:\nimay\bench\results'
$logs  = 'F:\nimay\bench\logs'
New-Item -ItemType Directory -Force -Path $out, $logs | Out-Null

$models = @(
    @{ id = 'gemma3-4b';        file = 'F:\nimay\models\gemma3-4b\gemma-3-4b-it-Q4_K_M.gguf';            ctx = 8192 },
    @{ id = 'qwen35-9b';        file = 'F:\nimay\models\qwen35-9b\Qwen3.5-9B-Q4_K_M.gguf';               ctx = 8192 },
    @{ id = 'gemma4-12b';       file = 'F:\nimay\models\gemma4-12b\gemma-4-12b-it-qat-q4_0.gguf';        ctx = 8192 },
    @{ id = 'gemma3-12b';       file = 'F:\nimay\models\gemma3-12b\gemma-3-12b-it-Q4_K_M.gguf';           ctx = 8192 },
    @{ id = 'mistral-nemo-12b'; file = 'F:\nimay\models\mistral-nemo-12b\Mistral-Nemo-Instruct-2407-Q4_K_M.gguf'; ctx = 8192 },
    @{ id = 'gpt-oss-20b';      file = 'F:\nimay\models\gpt-oss-20b\gpt-oss-20b-MXFP4.gguf';               ctx = 8192 }
)

$swAll = [System.Diagnostics.Stopwatch]::StartNew()

foreach ($m in $models) {
    if ($Only -and $m.id -ne $Only) { continue }
    if (-not (Test-Path $m.file)) {
        Write-Output ("=== HOPPER OVER {0}: fil mangler ({1})" -f $m.id, $m.file)
        continue
    }
    $log = Join-Path $logs ($m.id + '.log')
    $errlog = Join-Path $logs ($m.id + '.err.log')
    $resfile = Join-Path $out ('result_' + $m.id + '.json')
    Write-Output ""
    Write-Output ("================ {0} ================" -f $m.id)
    Write-Output ("  fil: {0} ({1:N2} GB)" -f (Split-Path $m.file -Leaf), ((Get-Item $m.file).Length/1GB))
    Write-Output ("  start: {0:HH:mm:ss}  [totalt {1:N0}s]" -f (Get-Date), $swAll.Elapsed.TotalSeconds)

    $argsList = @(
        '-m', $m.file,
        '--host', '127.0.0.1', '--port', "$Port",
        '-c', "$($m.ctx)", '-ngl', '99',
        '--jinja', '-fa', 'auto',
        '--reasoning-budget', '0',
        '--no-webui', '-np', '1',
        '-t', '8', '-lv', '4'
    )
    $t0 = Get-Date
    $p = Start-Process -FilePath "$bin\llama-server.exe" -ArgumentList $argsList `
        -RedirectStandardOutput $log -RedirectStandardError $errlog `
        -WindowStyle Hidden -PassThru
    Write-Output ("  server pid={0}" -f $p.Id)

    # Vent paa /health
    $ok = $false
    $deadline = (Get-Date).AddSeconds(420)
    while ((Get-Date) -lt $deadline) {
        if ($p.HasExited) { break }
        try {
            $r = Invoke-WebRequest -Uri "http://127.0.0.1:$Port/health" -TimeoutSec 4 -UseBasicParsing
            if ($r.StatusCode -eq 200) { $ok = $true; break }
        } catch { Start-Sleep -Milliseconds 700 }
    }
    $loadSec = ((Get-Date) - $t0).TotalSeconds
    if (-not $ok) {
        Write-Output ("  FEIL: serveren ble ikke klar ({0:N0}s). Se logg." -f $loadSec)
        if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue }
        continue
    }
    Write-Output ("  klar etter {0:N1}s" -f $loadSec)

    # GPU-bevismateriale fra serverloggen
    Write-Output "  --- GPU-bevis fra serverlogg ---"
    $ev = Get-Content $log, $errlog -ErrorAction SilentlyContinue |
        Where-Object { $_ -match 'device_info|using device|offloaded .* layers to GPU|model buffer size|KV buffer size|compute buffer size|SYCL0 *:' } |
        Select-Object -First 30
    $ev | ForEach-Object { Write-Output ("   | " + $_.Trim()) }
    $ev | Set-Content -Path (Join-Path $out ('evidence_' + $m.id + '.txt')) -Encoding utf8

    # Utilization-sampler i bakgrunnen
    $flag = Join-Path $env:TEMP ('gpuflag_' + $m.id)
    Set-Content -Path $flag -Value 'go'
    $sampler = Start-Job -ArgumentList $p.Id, $flag -ScriptBlock {
        param($srvPid, $flag)
        $max = 0; $n = 0; $sum = 0
        while (Test-Path -LiteralPath $flag) {
            $e = Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine -ErrorAction SilentlyContinue |
                 Where-Object { $_.Name -like "*pid_$srvPid*" }
            $local = 0
            foreach ($x in $e) { if ($x.UtilizationPercentage -gt $local) { $local = $x.UtilizationPercentage } }
            if ($local -gt 0) { $n++; $sum += $local }
            if ($local -gt $max) { $max = $local }
            Start-Sleep -Milliseconds 250
        }
        [pscustomobject]@{ max = $max; avg = if ($n) { [math]::Round($sum / $n, 1) } else { 0 }; samples = $n }
    }

    $tBench = Get-Date
    & python "$bench\bench_llm.py" --url "http://127.0.0.1:$Port" --model-id $m.id `
        --testpack "$bench\testpack.json" --out $resfile --server-pid $p.Id --warmup 2 --cold 2 2>&1 |
        ForEach-Object { Write-Output ("  " + $_) }
    $benchSec = ((Get-Date) - $tBench).TotalSeconds

    Remove-Item -LiteralPath $flag -Force -ErrorAction SilentlyContinue
    $util = Receive-Job -Job $sampler -Wait -AutoRemoveJob -ErrorAction SilentlyContinue
    Write-Output ("  GPU-utilisasjon for serverprosess: maks={0}% snitt={1}% ({2} samplinger)" -f $util.max, $util.avg, $util.samples)
    $util | ConvertTo-Json -Compress | Set-Content -Path (Join-Path $out ('util_' + $m.id + '.json')) -Encoding utf8

    Write-Output ("  bench ferdig paa {0:N0}s" -f $benchSec)
    if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue }
    Start-Sleep -Seconds 4
    Write-Output ("  [totalt {0:N0}s]" -f $swAll.Elapsed.TotalSeconds)
}

Write-Output ""
Write-Output "=== ALLE MODELLER FERDIG ==="
Get-ChildItem $out -Filter '*.json' -ErrorAction SilentlyContinue | ForEach-Object {
    Write-Output ("  {0,-28} {1,8:N1} KB" -f $_.Name, ($_.Length/1KB))
}
Write-Output "=== DONE-BENCH ==="
