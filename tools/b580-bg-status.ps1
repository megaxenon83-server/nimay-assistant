# Status for modellnedlastingene (skriptet er trygt a kjore flere ganger)
$ErrorActionPreference = 'Continue'

Write-Output "=== ollama-prosesser ==="
Get-Process ollama -ErrorAction SilentlyContinue | Select-Object Id, ProcessName, @{n='CPU_s';e={[int]$_.CPU}} | Format-Table -AutoSize

Write-Output "=== storrelse pa ollama-modeller ==="
$dir = "$env:USERPROFILE\.ollama\models"
if (Test-Path $dir) {
    $bytes = (Get-ChildItem $dir -Recurse -File -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum
    "{0:N1} GB totalt" -f ($bytes / 1GB)
} else { "mangler" }

Write-Output "=== siste logg ==="
Get-Content 'F:\nimay\bench\pull.log' -Tail 6 -ErrorAction SilentlyContinue

Write-Output "=== starter STT-nedlasting i bakgrunnen ==="
$already = Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*b580-download-stt*' }
if (-not $already) {
    Start-Process powershell -ArgumentList '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', 'F:\nimay\tools\b580-download-stt.ps1' -WindowStyle Hidden
    Write-Output "startet"
} else {
    Write-Output "kjorer allerede"
}
