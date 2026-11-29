# Sjekker STT-muligheter pa B580 og status for modellnedlastingen
$ErrorActionPreference = 'Continue'
$py = 'F:\nimay\envs\voice\Scripts\python.exe'

Write-Output "=== STT-pakker ==="
& $py -c "import importlib.util as u; print('faster_whisper', bool(u.find_spec('faster_whisper')))" 2>&1

Write-Output "=== whisper-modeller i cache ==="
$cache = 'F:\nimay\hf\hub'
Get-ChildItem $cache -Directory -ErrorAction SilentlyContinue | Where-Object { $_.Name -match 'whisper' } | Select-Object -First 5 Name

Write-Output "=== nedlasting av LLM-er ==="
Get-Content 'F:\nimay\bench\pull.log' -Tail 12 -ErrorAction SilentlyContinue

Write-Output "=== installerte modeller na ==="
& ollama list 2>&1 | Select-Object -First 14
