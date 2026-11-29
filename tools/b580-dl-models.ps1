$ProgressPreference = 'SilentlyContinue'
$ErrorActionPreference = 'Continue'
$env:HF_HOME = 'F:\nimay\hf'
$env:HF_HUB_DISABLE_SYMLINKS_WARNING = '1'
$root = 'F:\nimay\models'
New-Item -ItemType Directory -Force -Path $root | Out-Null

# short-name, repo, file
$jobs = @(
    @('qwen35-9b',   'unsloth/Qwen3.5-9B-GGUF',                    'Qwen3.5-9B-Q4_K_M.gguf'),
    @('gemma4-12b',  'google/gemma-4-12B-it-qat-q4_0-gguf',        'gemma-4-12b-it-qat-q4_0.gguf'),
    @('gemma3-12b',  'ggml-org/gemma-3-12b-it-GGUF',               'gemma-3-12b-it-Q4_K_M.gguf'),
    @('gemma3-4b',   'ggml-org/gemma-3-4b-it-GGUF',                'gemma-3-4b-it-Q4_K_M.gguf'),
    @('mistral-nemo-12b', 'bartowski/Mistral-Nemo-Instruct-2407-GGUF', 'Mistral-Nemo-Instruct-2407-Q4_K_M.gguf')
)

$sw = [System.Diagnostics.Stopwatch]::StartNew()
foreach ($j in $jobs) {
    $short = $j[0]; $repo = $j[1]; $file = $j[2]
    $dest = Join-Path $root $short
    $path = Join-Path $dest $file
    if ((Test-Path $path) -and ((Get-Item $path).Length -gt 100000000)) {
        Write-Output ("SKIP {0} ({1:N2} GB finnes)" -f $short, ((Get-Item $path).Length/1GB))
        continue
    }
    New-Item -ItemType Directory -Force -Path $dest | Out-Null
    Write-Output ("=== HENTER {0}  <- {1} :: {2}  [{3:N0}s]" -f $short, $repo, $file, $sw.Elapsed.TotalSeconds)
    $t0 = Get-Date
    & hf download $repo $file --local-dir $dest 2>&1 | Out-String | ForEach-Object { Write-Output ("  | " + ($_ -replace "`r?`n", "`n  | ").TrimEnd(" |")) }
    $dt = (Get-Date) - $t0
    if (Test-Path $path) {
        Write-Output ("  OK {0:N2} GB in {1:N0}s ({2:N1} MB/s)" -f ((Get-Item $path).Length/1GB), $dt.TotalSeconds, ((Get-Item $path).Length/1MB)/[Math]::Max(1,$dt.TotalSeconds))
    } else {
        Write-Output ("  FEILET etter {0:N0}s" -f $dt.TotalSeconds)
    }
}

Write-Output ""
Write-Output ("=== TOTALT {0:N0}s -- innhold i {1} ===" -f $sw.Elapsed.TotalSeconds, $root)
Get-ChildItem $root -Recurse -Filter '*.gguf' | ForEach-Object {
    Write-Output ("{0,-70} {1,7:N2} GB" -f $_.FullName.Replace("$root\", ''), ($_.Length/1GB))
}
Write-Output "=== DONE-DOWNLOAD ==="
