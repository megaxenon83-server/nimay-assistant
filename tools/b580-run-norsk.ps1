# Kjorer norsk-testen synkront
$ErrorActionPreference = 'Continue'
$py = 'F:\nimay\envs\voice\Scripts\python.exe'
$env:PYTHONIOENCODING = 'utf-8'
$env:PYTHONPATH = 'F:\nimay\app'
Set-Location 'F:\nimay\app'
$models = $args
if (-not $models -or $models.Count -eq 0) { $models = @('qwen3.5:4b', 'gemma4:e2b') }
Write-Output ("tester: {0}" -f ($models -join ', '))
& $py 'F:\nimay\tools\bench_norsk.py' @models 2>&1
Write-Output ("kode {0}" -f $LASTEXITCODE)
