# Nimay Fase 1 - Python-miljo for stemmetesting pa Intel Arc B580 (Windows)
# Kjores pa B580-maskinen via tools/rwin.py --script
$ErrorActionPreference = 'Stop'
$root = 'F:\nimay'
$env:HF_HOME = Join-Path $root 'hf'
$env:PIP_CACHE_DIR = Join-Path $root 'pip-cache'
New-Item -ItemType Directory -Force -Path $root, $env:HF_HOME, (Join-Path $root 'envs'), (Join-Path $root 'samples'), (Join-Path $root 'log') | Out-Null

$venv = Join-Path $root 'envs\voice'
$py = Join-Path $venv 'Scripts\python.exe'
if (-not (Test-Path -LiteralPath $py)) {
    Write-Output "[setup] Oppretter venv $venv"
    python -m venv $venv
}

Write-Output "[setup] pip/setuptools"
& $py -m pip install --disable-pip-version-check --upgrade pip wheel setuptools *> (Join-Path $root 'log\pip-base.log')

Write-Output "[setup] PyTorch XPU (Intel Arc)"
& $py -m pip install --disable-pip-version-check torch torchaudio --index-url https://download.pytorch.org/whl/xpu *> (Join-Path $root 'log\pip-torch.log')
if ($LASTEXITCODE -ne 0) {
    Write-Output "[setup] XPU-installasjon feilet, prover 2.9.1+xpu"
    & $py -m pip install --disable-pip-version-check torch==2.9.1 torchaudio==2.9.1 --index-url https://download.pytorch.org/whl/xpu *> (Join-Path $root 'log\pip-torch2.log')
}
Write-Output "[setup] torch-status:"
& $py -c "import torch; print('torch', torch.__version__); print('xpu', getattr(torch,'xpu',None) and torch.xpu.is_available()); print('devices', torch.xpu.device_count() if hasattr(torch,'xpu') else 0)"
Write-Output "[setup] FERDIG (torch)"
