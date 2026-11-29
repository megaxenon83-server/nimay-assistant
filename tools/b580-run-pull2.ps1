# Starter den sekvensielle nedlastingen i bakgrunnen
$ErrorActionPreference = 'Continue'
$dir = 'F:\nimay\bench'
New-Item -ItemType Directory -Force -Path $dir | Out-Null
$a = @{
    FilePath = 'powershell.exe'
    ArgumentList = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', 'F:\nimay\tools\b580-pull2.ps1')
    WindowStyle = 'Hidden'
    PassThru = $true
    RedirectStandardOutput = (Join-Path $dir 'pull2.out')
    RedirectStandardError = (Join-Path $dir 'pull2.err')
}
$p = Start-Process @a
Write-Output ("nedlasting startet, pid {0}" -f $p.Id)
