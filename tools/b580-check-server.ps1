# Sjekker om B580 er klar til a kjore Nimay-tjeneren
$ErrorActionPreference = 'Continue'
Write-Output "=== venv ==="
Test-Path F:\nimay\envs\voice\Scripts\python.exe
Write-Output "=== HF-cache ==="
Get-ChildItem F:\nimay\hf\hub -Directory -ErrorAction SilentlyContinue | Select-Object -First 4 Name
Write-Output "=== app ==="
Get-Content F:\nimay\app\version.txt -Raw
Test-Path F:\nimay\app\nimay\voice_server.py
Write-Output "=== port 8088 opptatt? ==="
(Get-NetTCPConnection -LocalPort 8088 -ErrorAction SilentlyContinue | Measure-Object).Count
Write-Output "=== torch/xpu ==="
$py = 'F:\nimay\envs\voice\Scripts\python.exe'
& $py -c "import torch; print(torch.__version__, 'xpu:', torch.xpu.is_available(), torch.xpu.get_device_name(0) if torch.xpu.is_available() else '')"
Write-Output "=== pakker ==="
& $py -c "import importlib.util as u; print('fastapi', bool(u.find_spec('fastapi')), '| uvicorn', bool(u.find_spec('uvicorn')), '| qrcode', bool(u.find_spec('qrcode')), '| PIL', bool(u.find_spec('PIL')))"
