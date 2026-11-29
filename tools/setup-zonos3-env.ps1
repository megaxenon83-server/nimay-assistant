# Nimay Fase 1 - miljo for ZONOS3-Mini (Apache-2.0, 100M aktive parametere)
$ErrorActionPreference = 'Stop'
$root = 'C:\Prosjekter\nimay-assistant'
$venv = Join-Path $root 'envs\zonos3'
$py = Join-Path $venv 'Scripts\python.exe'
if (-not (Test-Path -LiteralPath $py)) { python -m venv $venv }
& $py -m pip install --disable-pip-version-check --quiet --upgrade pip wheel setuptools
& $py -m pip install --disable-pip-version-check --no-input torch torchaudio --index-url https://download.pytorch.org/whl/cu128
& $py -m pip install --disable-pip-version-check --no-input "transformers>=5" safetensors zyphra-textnorm soundfile numpy psutil huggingface_hub
& $py -c "import torch, transformers; print('torch', torch.__version__, 'cuda', torch.cuda.is_available(), 'tf', transformers.__version__)"
Write-Output "FERDIG zonos3-env"
