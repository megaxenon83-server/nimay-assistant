# Hva kjorer pa B580, og hva sier loggene?
$ErrorActionPreference = 'Continue'
Write-Output "=== prosesser ==="
Get-CimInstance Win32_Process |
    Where-Object { $_.Name -match 'python|ollama|powershell' } |
    Select-Object ProcessId, Name, @{n = 'cmd'; e = { $_.CommandLine.Substring(0, [Math]::Min(90, $_.CommandLine.Length)) } } |
    Format-Table -AutoSize

Write-Output "=== filer i bench ==="
Get-ChildItem 'F:\nimay\bench' -ErrorAction SilentlyContinue | Select-Object Name, Length, LastWriteTime | Format-Table -AutoSize

Write-Output "=== bench.err ==="
Get-Content 'F:\nimay\bench\bench.err' -Tail 8 -ErrorAction SilentlyContinue
Write-Output "=== pull2.err ==="
Get-Content 'F:\nimay\bench\pull2.err' -Tail 5 -ErrorAction SilentlyContinue
Write-Output "=== pull2.out ==="
Get-Content 'F:\nimay\bench\pull2.out' -Tail 5 -ErrorAction SilentlyContinue
