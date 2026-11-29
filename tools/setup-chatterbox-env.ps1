# Nimay Fase 1 - eget miljo for Chatterbox (MIT) og Piper-baseline
$ErrorActionPreference = 'Stop'
$root = 'C:\Prosjekter\nimay-assistant'
$venv = Join-Path $root 'envs\chatterbox'
$py = Join-Path $venv 'Scripts\python.exe'
if (-not (Test-Path -LiteralPath $py)) { python -m venv $venv }
& $py -m pip install --disable-pip-version-check --quiet --upgrade pip wheel setuptools
& $py -m pip install --disable-pip-version-check --no-input torch torchaudio --index-url https://download.pytorch.org/whl/cu128
& $py -m pip install --disable-pip-version-check --no-input chatterbox-tts piper-tts soundfile numpy psutil
& $py -c "import torch, chatterbox; print('torch', torch.__version__, 'cuda', torch.cuda.is_available())"
Write-Output "FERDIG chatterbox-env"
