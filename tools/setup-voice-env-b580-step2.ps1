# Nimay Fase 1 - steg 2 for B580: installer voxcpm og hjelpepakker (torch XPU er allerede pa plass)
$ErrorActionPreference = 'Stop'
$root = 'F:\nimay'
$env:HF_HOME = Join-Path $root 'hf'
$env:PIP_CACHE_DIR = Join-Path $root 'pip-cache'
$env:HF_HUB_DISABLE_SYMLINKS_WARNING = '1'
$py = Join-Path $root 'envs\voice\Scripts\python.exe'

Write-Output "[steg2] numpy forst (torch trenger den)"
& $py -m pip install --disable-pip-version-check --no-input numpy *> (Join-Path $root 'log\pip-numpy.log')

Write-Output "[steg2] voxcpm + hjelpepakker"
& $py -m pip install --disable-pip-version-check --no-input voxcpm soundfile psutil faster-whisper *> (Join-Path $root 'log\pip-voxcpm.log')
$rc = $LASTEXITCODE
Write-Output "[steg2] pip rc=$rc"

Write-Output "[steg2] versjoner"
& $py -c "import torch,numpy,sys; print('py',sys.version.split()[0]); print('torch',torch.__version__); print('xpu',torch.xpu.is_available(), torch.xpu.get_device_name(0) if torch.xpu.is_available() else '-'); print('numpy',numpy.__version__)"
Write-Output "[steg2] FERDIG"
