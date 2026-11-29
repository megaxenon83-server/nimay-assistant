# Kjorer benken synkront (SSH-okten holder prosessen i live)
$ErrorActionPreference = 'Continue'
$py = 'F:\nimay\envs\voice\Scripts\python.exe'
$env:PYTHONIOENCODING = 'utf-8'
$env:PYTHONPATH = 'F:\nimay\app'
Set-Location 'F:\nimay\app'

$models = $args
if (-not $models -or $models.Count -eq 0) { $models = @('qwen3.5:4b') }

Write-Output ("benker: {0}" -f ($models -join ', '))
& $py 'F:\nimay\tools\bench_models.py' @models 2>&1
Write-Output ("ferdig, kode {0}" -f $LASTEXITCODE)
