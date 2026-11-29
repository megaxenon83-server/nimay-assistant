$ProgressPreference = 'SilentlyContinue'
$ErrorActionPreference = 'Continue'
$sycl = 'F:\nimay\bin\sycl'
$vulk = 'F:\nimay\bin\vulkan'
$model = 'F:\nimay\models\gemma4-12b\gemma-4-12b-it-qat-q4_0.gguf'
$res = 'F:\nimay\bench\results\llamabench_gemma4-12b-gpu.md'

Write-Output "=== VRAM for re-test ==="
& "$sycl\llama-cli.exe" --list-devices 2>&1 | Out-String
Write-Output "--- GPU-bruk per prosess ---"
Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUProcessMemory -ErrorAction SilentlyContinue |
  ForEach-Object {
      $m = [regex]::Match($_.Name, 'pid_(\d+)_')
      if ($m.Success) {
          $id = [int]$m.Groups[1].Value
          if ($_.DedicatedUsage -gt 50MB) {
              $pp = Get-Process -Id $id -ErrorAction SilentlyContinue
              [pscustomobject]@{ PID = $id; Navn = if ($pp) { $pp.ProcessName } else { '?' }; MB = [math]::Round($_.DedicatedUsage/1MB, 0) }
          }
      }
  } | Sort-Object MB -Descending | Format-Table -AutoSize | Out-String

"" | Set-Content -Path $res -Encoding utf8
Add-Content -Path $res -Value "## gemma4-12b, GPU-backender (re-test etter VRAM-lekkasje)`n" -Encoding utf8

foreach ($cfg in @(
    @{ navn = 'SYCL (-ngl 99)';   exe = "$sycl\llama-bench.exe" },
    @{ navn = 'Vulkan (-ngl 99)'; exe = "$vulk\llama-bench.exe" }
)) {
    Write-Output ("--- " + $cfg.navn + " ---")
    Add-Content -Path $res -Value ("### " + $cfg.navn) -Encoding utf8
    $o = & $cfg.exe -m $model -ngl 99 -p 512 -n 128 -r 2 -o md 2>&1 | Out-String
    $o -split "`n" | Where-Object { $_ -match '\|.*\|' -or $_ -match 'error|cannot allocate|free of' } | ForEach-Object { Write-Output ("  " + $_.Trim()) }
    Add-Content -Path $res -Value $o -Encoding utf8
    Add-Content -Path $res -Value "" -Encoding utf8
    Start-Sleep -Seconds 5
}
Write-Output "=== DONE-RETEST ==="
