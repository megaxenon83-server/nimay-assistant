# Starter Nimay-tjeneren pa B580 med XPU og QR-pairing ved oppstart.
$ErrorActionPreference = 'Continue'
$root = 'F:\nimay\app'
$env:HF_HOME = 'F:\nimay\hf'
$env:HF_HUB_DISABLE_SYMLINKS_WARNING = '1'
$env:PYTHONIOENCODING = 'utf-8'
$env:PYTHONPATH = $root
$py = 'F:\nimay\envs\voice\Scripts\python.exe'

Set-Location $root
Write-Output "[nimay] starter $(Get-Date -Format o) fra $root"
& $py -m nimay.voice_server --port 8088 --device xpu --preload --pair-on-start
Write-Output "[nimay] avsluttet $(Get-Date -Format o) rc=$LASTEXITCODE"
