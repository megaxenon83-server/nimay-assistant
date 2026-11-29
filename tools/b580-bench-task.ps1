# Benk som planlagt oppgave: skriver til F:\nimay\bench\bench.log
$ErrorActionPreference = 'Continue'
$dir = 'F:\nimay\bench'
New-Item -ItemType Directory -Force -Path $dir | Out-Null
$log = Join-Path $dir 'bench.log'

$py = 'F:\nimay\envs\voice\Scripts\python.exe'
$env:PYTHONIOENCODING = 'utf-8'
$env:PYTHONPATH = 'F:\nimay\app'
Set-Location 'F:\nimay\app'

$models = @('qwen3.5:4b')
if (Test-Path 'F:\nimay\bench\models-to-bench.txt') {
    $models = Get-Content 'F:\nimay\bench\models-to-bench.txt' | Where-Object { $_.Trim() -ne '' }
}

"start $(Get-Date -Format o): $($models -join ', ')" | Out-File -FilePath $log -Encoding UTF8 -Append
& $py 'F:\nimay\tools\bench_models.py' @models 2>&1 | Out-File -FilePath $log -Encoding UTF8 -Append
"ferdig $(Get-Date -Format o)" | Out-File -FilePath $log -Encoding UTF8 -Append
