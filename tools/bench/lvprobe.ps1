param([int]$Port = 8093, [string]$Model = 'F:\nimay\models\qwen35-9b\Qwen3.5-9B-Q4_K_M.gguf')
$ProgressPreference = 'SilentlyContinue'
$ErrorActionPreference = 'Continue'
$bin = 'F:\nimay\bin\sycl'
$log = 'F:\nimay\bench\logs\lvprobe.out.log'
$errlog = 'F:\nimay\bench\logs\lvprobe.err.log'
$argsList = @('-m', $Model, '--host', '127.0.0.1', '--port', "$Port", '-c', '4096',
              '-ngl', '99', '--jinja', '-fa', 'auto', '--reasoning-budget', '0',
              '--no-webui', '-np', '1', '-t', '8', '-lv', '4')
$p = Start-Process -FilePath "$bin\llama-server.exe" -ArgumentList $argsList `
     -RedirectStandardOutput $log -RedirectStandardError $errlog -WindowStyle Hidden -PassThru
Write-Output "pid=$($p.Id) - venter paa health"
$deadline = (Get-Date).AddSeconds(300)
while ((Get-Date) -lt $deadline) {
    if ($p.HasExited) { break }
    try { if ((Invoke-WebRequest "http://127.0.0.1:$Port/health" -TimeoutSec 4 -UseBasicParsing).StatusCode -eq 200) { break } }
    catch { Start-Sleep -Milliseconds 600 }
}
Write-Output "=== linjer med SYCL / device / buffer / offload ==="
Get-Content $log, $errlog -ErrorAction SilentlyContinue |
  Where-Object { $_ -match 'SYCL|device|buffer|offload|backend|backend_device' } |
  Select-Object -First 60 | ForEach-Object { Write-Output $_ }
Write-Output "=== forste 40 linjer uansett ==="
Get-Content $log, $errlog -ErrorAction SilentlyContinue | Select-Object -First 40
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue }
Write-Output "=== stoppet ==="
