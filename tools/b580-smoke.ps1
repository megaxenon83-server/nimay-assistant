# Kjor royk-test av VoxCPM2 pa B580 med XPU (eksplisitt device)
$ErrorActionPreference = 'Continue'
$root = 'F:\nimay'
$env:HF_HOME = Join-Path $root 'hf'
$env:HF_HUB_DISABLE_SYMLINKS_WARNING = '1'
$py = Join-Path $root 'envs\voice\Scripts\python.exe'
Write-Output "[b580-smoke] starter $(Get-Date -Format o)"
& $py (Join-Path $root 'tools\smoke_voxcpm.py') --device xpu --out (Join-Path $root 'samples\_smoke_b580_xpu.wav')
Write-Output "[b580-smoke] ferdig rc=$LASTEXITCODE $(Get-Date -Format o)"
