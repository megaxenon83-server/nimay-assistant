param([int]$Port = 8095)
$ProgressPreference = 'SilentlyContinue'
$ErrorActionPreference = 'Continue'
$bin   = 'F:\nimay\bin\sycl'
$bench = 'F:\nimay\bench'
$out   = 'F:\nimay\bench\results'

$models = @(
    @{ id = 'gemma3-4b';        file = 'F:\nimay\models\gemma3-4b\gemma-3-4b-it-Q4_K_M.gguf' },
    @{ id = 'qwen35-9b';        file = 'F:\nimay\models\qwen35-9b\Qwen3.5-9B-Q4_K_M.gguf' },
    @{ id = 'gemma4-12b';       file = 'F:\nimay\models\gemma4-12b\gemma-4-12b-it-qat-q4_0.gguf' },
    @{ id = 'gemma3-12b';       file = 'F:\nimay\models\gemma3-12b\gemma-3-12b-it-Q4_K_M.gguf' },
    @{ id = 'mistral-nemo-12b'; file = 'F:\nimay\models\mistral-nemo-12b\Mistral-Nemo-Instruct-2407-Q4_K_M.gguf' },
    @{ id = 'gpt-oss-20b';      file = 'F:\nimay\models\gpt-oss-20b\gpt-oss-20b-MXFP4.gguf' }
)

foreach ($m in $models) {
    if (-not (Test-Path $m.file)) { Write-Output ("hopper over {0} (mangler fil)" -f $m.id); continue }
    $log = "F:\nimay\bench\logs\cold-$($m.id).err.log"
    Write-Output ""
    Write-Output ("======== kald prefill: {0} ========" -f $m.id)
    $p = Start-Process -FilePath "$bin\llama-server.exe" -ArgumentList @(
        '-m', $m.file, '--host', '127.0.0.1', '--port', "$Port",
        '-c', '8192', '-ngl', '99', '--jinja', '-fa', 'auto',
        '--reasoning-budget', '0', '--no-webui', '-np', '1', '-t', '8', '-lv', '4'
    ) -RedirectStandardOutput "F:\nimay\bench\logs\cold-$($m.id).log" `
      -RedirectStandardError $log -WindowStyle Hidden -PassThru
    $deadline = (Get-Date).AddSeconds(420)
    $ok = $false
    while ((Get-Date) -lt $deadline) {
        if ($p.HasExited) { break }
        try { if ((Invoke-WebRequest "http://127.0.0.1:$Port/health" -TimeoutSec 4 -UseBasicParsing).StatusCode -eq 200) { $ok = $true; break } }
        catch { Start-Sleep -Milliseconds 700 }
    }
    if (-not $ok) {
        Write-Output "  FEIL: serveren ble ikke klar"
        if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue }
        continue
    }
    Get-Content $log -ErrorAction SilentlyContinue |
        Where-Object { $_ -match 'using device|offloaded .* layers to GPU|model buffer size|KV buffer size' } |
        Select-Object -First 8 | ForEach-Object { Write-Output ("   | " + $_.Trim()) }

    & python "$bench\cold_prefill.py" --url "http://127.0.0.1:$Port" --model-id $m.id `
        --testpack "$bench\testpack.json" --out (Join-Path $out ('cold_' + $m.id + '.json')) `
        --server-pid $p.Id --n 3 --warmup 2 2>&1 | ForEach-Object { Write-Output ("  " + $_) }

    if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue }
    Start-Sleep -Seconds 5
}
Write-Output ""
Write-Output "=== DONE-COLD ==="
