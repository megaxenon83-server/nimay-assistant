param()
$ProgressPreference = 'SilentlyContinue'
$ErrorActionPreference = 'Continue'
$sycl = 'F:\nimay\bin\sycl'
$vulk = 'F:\nimay\bin\vulkan'
$out  = 'F:\nimay\bench\results'

$models = @(
    @{ id = 'qwen35-9b';  file = 'F:\nimay\models\qwen35-9b\Qwen3.5-9B-Q4_K_M.gguf' },
    @{ id = 'gemma4-12b'; file = 'F:\nimay\models\gemma4-12b\gemma-4-12b-it-qat-q4_0.gguf' }
)

foreach ($m in $models) {
    $res = Join-Path $out ('llamabench_' + $m.id + '.md')
    "" | Set-Content -Path $res -Encoding utf8
    Write-Output ""
    Write-Output ("=== llama-bench {0} ===" -f $m.id)
    Write-Output ("modell: {0} ({1:N2} GB)" -f (Split-Path $m.file -Leaf), ((Get-Item $m.file).Length/1GB))
    Add-Content -Path $res -Value ("## " + $m.id + " - " + (Split-Path $m.file -Leaf) + "`n") -Encoding utf8

    foreach ($cfg in @(
        @{ navn = 'CPU (-ngl 0, SYCL-bygg)'; exe = "$sycl\llama-bench.exe"; ngl = '0' },
        @{ navn = 'SYCL (-ngl 99)';          exe = "$sycl\llama-bench.exe"; ngl = '99' },
        @{ navn = 'Vulkan (-ngl 99)';        exe = "$vulk\llama-bench.exe"; ngl = '99' }
    )) {
        Write-Output ("--- " + $cfg.navn + " ---")
        Add-Content -Path $res -Value ("### " + $cfg.navn) -Encoding utf8
        if (-not (Test-Path $cfg.exe)) { Write-Output "  mangler $($cfg.exe)"; continue }
        $o = & $cfg.exe -m $m.file -ngl $cfg.ngl -p 512 -n 128 -r 2 -o md 2>&1 | Out-String
        $o -split "`n" | Where-Object { $_.Trim() -ne '' } | ForEach-Object { Write-Output ("  " + $_) }
        Add-Content -Path $res -Value $o -Encoding utf8
        Add-Content -Path $res -Value "" -Encoding utf8
    }
}
Write-Output ""
Write-Output "=== DONE-LLAMABENCH ==="
