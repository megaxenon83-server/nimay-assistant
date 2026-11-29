# Henter gemma4:e2b og benker den, synkront.
$ErrorActionPreference = 'Continue'
$ollama = 'C:\Users\Megaxenon\AppData\Local\Programs\Ollama\ollama.exe'
$py = 'F:\nimay\envs\voice\Scripts\python.exe'
$env:PYTHONIOENCODING = 'utf-8'
$env:PYTHONPATH = 'F:\nimay\app'
Set-Location 'F:\nimay\app'

$model = 'gemma4:e2b'

Write-Output "=== henter $model ==="
& $ollama pull $model 2>&1 | Select-Object -Last 4
Write-Output ("pull-kode: {0}" -f $LASTEXITCODE)

if ($LASTEXITCODE -eq 0) {
    Write-Output "=== benker $model ==="
    & $py 'F:\nimay\tools\bench_models.py' $model 2>&1
    Write-Output ("benk-kode: {0}" -f $LASTEXITCODE)
} else {
    Write-Output "nedlasting feilet"
}
