# Nimay - Fase 1: reproduserbart Python-miljo for stemmetesting (Windows, NVIDIA)
# Kjores: pwsh -File tools\setup-voice-env.ps1
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$venv = Join-Path $root 'envs\voice'
$py = Join-Path $venv 'Scripts\python.exe'

if (-not (Test-Path -LiteralPath $py)) {
    Write-Host "[setup] Oppretter venv: $venv"
    python -m venv $venv
}
Write-Host "[setup] Oppgraderer pip"
& $py -m pip install --disable-pip-version-check --upgrade pip wheel setuptools

Write-Host "[setup] Installerer PyTorch (CUDA 12.8)"
& $py -m pip install --disable-pip-version-check torch torchaudio --index-url https://download.pytorch.org/whl/cu128

Write-Host "[setup] Installerer TTS/STT-pakker"
& $py -m pip install --disable-pip-version-check voxcpm soundfile numpy psutil nvidia-ml-py faster-whisper
# Chatterbox (MIT) og Zonos3 (Apache-2.0) installeres separat fordi de har tunge avhengigheter:
#   & $py -m pip install chatterbox-tts
#   & $py -m pip install zonos3

Write-Host "[setup] Versjoner:"
& $py -c "import torch, sys; print('python', sys.version.split()[0]); print('torch', torch.__version__, 'cuda', torch.cuda.is_available(), torch.version.cuda); print('gpu', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'none')"
Write-Host "[setup] FERDIG"
