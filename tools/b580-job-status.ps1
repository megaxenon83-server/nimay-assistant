# Status for benk og nedlasting
$ErrorActionPreference = 'Continue'
Write-Output "=== bench.log ==="
Get-Content 'F:\nimay\bench\bench.log' -Tail 40 -ErrorAction SilentlyContinue
Write-Output "=== results.json finnes? ==="
Test-Path 'F:\nimay\bench\results.json'
Write-Output "=== pull.log ==="
Get-Content 'F:\nimay\bench\pull.log' -Tail 8 -ErrorAction SilentlyContinue
Write-Output "=== modeller ==="
& 'C:\Users\Megaxenon\AppData\Local\Programs\Ollama\ollama.exe' list 2>&1 | Select-Object -First 12
