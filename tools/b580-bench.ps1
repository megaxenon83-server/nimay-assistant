# Kjor full VoxCPM2-bench pa Arc B580 (XPU)
$ErrorActionPreference = 'Continue'
$root = 'F:\nimay'
$env:HF_HOME = Join-Path $root 'hf'
$env:HF_HUB_DISABLE_SYMLINKS_WARNING = '1'
$py = Join-Path $root 'envs\voice\Scripts\python.exe'
Write-Output "[b580-bench] starter $(Get-Date -Format o)"
& $py (Join-Path $root 'tools\bench_voxcpm.py') --device xpu --out (Join-Path $root 'samples\voxcpm2-b580') --max-len 2048 --streaming-items 3
Write-Output "[b580-bench] ferdig rc=$LASTEXITCODE $(Get-Date -Format o)"
