# Start Ollama pa B580 med nettverkstilgang (for to-GPU-testen)
$ErrorActionPreference = 'Continue'
$env:OLLAMA_HOST = '0.0.0.0:11434'
$env:OLLAMA_KEEP_ALIVE = '30m'
$env:OLLAMA_NUM_PARALLEL = '2'
Write-Output "[ollama] starter $(Get-Date -Format o) host=$env:OLLAMA_HOST"
& "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" serve
