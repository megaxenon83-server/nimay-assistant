# Starter modellnedlastingen som en losrevet bakgrunnsprosess.
$ErrorActionPreference = 'Continue'
$dir = 'F:\nimay\bench'
New-Item -ItemType Directory -Force -Path $dir | Out-Null
$script = 'F:\nimay\tools\b580-pull.ps1'
$p = Start-Process -FilePath 'powershell.exe' `
    -ArgumentList '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $script `
    -WindowStyle Hidden -PassThru `
    -RedirectStandardOutput (Join-Path $dir 'pull.out') `
    -RedirectStandardError (Join-Path $dir 'pull.err')
Write-Output ("startet pid {0}" -f $p.Id)
Start-Sleep -Seconds 20
Write-Output "=== logg ==="
if (Test-Path (Join-Path $dir 'pull.log')) { Get-Content (Join-Path $dir 'pull.log') -Tail 8 } else { "ingen logg enna" }
