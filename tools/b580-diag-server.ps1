# Diagnose: hvorfor starter ikke tjeneren pa B580?
$ErrorActionPreference = 'Continue'
$root = 'F:\nimay\app'
$env:HF_HOME = 'F:\nimay\hf'
$env:PYTHONPATH = $root
$env:PYTHONIOENCODING = 'utf-8'
$py = 'F:\nimay\envs\voice\Scripts\python.exe'

Write-Output "=== logg finnes? ==="
Test-Path F:\nimay\b580-start-server.log
Write-Output "=== oppgave ==="
schtasks /Query /TN "Nimay Server" /FO LIST /V 2>&1 | Select-String -Pattern 'Status|Last Run Time|Last Result|Task To Run' | ForEach-Object { $_.Line.Trim() }
Write-Output "=== import-test ==="
Set-Location $root
& $py -c "import nimay.voice_server as v; print('import ok', v.MODEL_VERSION)"
Write-Output "rc=$LASTEXITCODE"
Write-Output "=== python kjorer? ==="
Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Select-Object ProcessId, @{n='cmd'; e = { $_.CommandLine.Substring(0, [Math]::Min(110, $_.CommandLine.Length)) } }
