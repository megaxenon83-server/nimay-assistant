# Viser STT-loggen og sjekker om modellen ligger i cache
$ErrorActionPreference = 'Continue'
Write-Output "=== stt.log ==="
Get-Content 'F:\nimay\bench\stt.log' -Tail 20 -ErrorAction SilentlyContinue
Write-Output "=== whisper i cache ==="
Get-ChildItem 'F:\nimay\hf\hub' -Directory -ErrorAction SilentlyContinue |
    Where-Object { $_.Name -like '*whisper*' } | Select-Object -First 3 Name
