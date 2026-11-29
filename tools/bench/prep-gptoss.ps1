$ProgressPreference = 'SilentlyContinue'
$env:HF_HOME = 'F:\nimay\hf'
$env:HF_HUB_DISABLE_SYMLINKS_WARNING = '1'
$dest = 'F:\nimay\models\gpt-oss-20b'
New-Item -ItemType Directory -Force -Path $dest | Out-Null
$path = Join-Path $dest 'gpt-oss-20b-MXFP4.gguf'
if ((Test-Path $path) -and ((Get-Item $path).Length -gt 1000000000)) {
    Write-Output "SKIP finnes"
} else {
    $t0 = Get-Date
    & hf download 'ggml-org/gpt-oss-20b-GGUF' 'gpt-oss-20b-MXFP4.gguf' --local-dir $dest 2>&1 |
        Where-Object { $_ -match 'OK|path:|rror' } | ForEach-Object { Write-Output ("  | " + $_) }
    Write-Output ("  brukte {0:N0}s" -f ((Get-Date) - $t0).TotalSeconds)
}
if (Test-Path $path) {
    Write-Output ("gpt-oss-20b-MXFP4.gguf {0:N2} GB" -f ((Get-Item $path).Length/1GB))
}
# Rydd bort gamle smoketest-resultater
$r = 'F:\nimay\bench\results'
if (Test-Path $r) {
    New-Item -ItemType Directory -Force -Path 'F:\nimay\bench\results\smoke1' | Out-Null
    Get-ChildItem $r -File | Where-Object { $_.Name -like 'result_*' -or $_.Name -like 'util_*' } |
        Move-Item -Destination 'F:\nimay\bench\results\smoke1' -Force
    Write-Output "gamle resultater flyttet til smoke1"
}
Write-Output "=== PREP-DONE ==="
