# Starter benken i bakgrunnen (skriver til F:\nimay\bench\bench.log)
$ErrorActionPreference = 'Continue'
$dir = 'F:\nimay\bench'
New-Item -ItemType Directory -Force -Path $dir | Out-Null

$models = $args
if (-not $models -or $models.Count -eq 0) { $models = @('qwen3.5:4b', 'qwen2.5:1.5b') }

$py = 'F:\nimay\envs\voice\Scripts\python.exe'
$env:PYTHONIOENCODING = 'utf-8'
$env:PYTHONPATH = 'F:\nimay\app'
Set-Location 'F:\nimay\app'

$argList = @('F:\nimay\tools\bench_models.py') + $models
$a = @{
    FilePath = $py
    ArgumentList = $argList
    WorkingDirectory = 'F:\nimay\app'
    WindowStyle = 'Hidden'
    PassThru = $true
    RedirectStandardOutput = (Join-Path $dir 'bench.log')
    RedirectStandardError = (Join-Path $dir 'bench.err')
}
$p = Start-Process @a
Write-Output ("benk startet, pid {0}, modeller: {1}" -f $p.Id, ($models -join ', '))
