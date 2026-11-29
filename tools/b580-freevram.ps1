$ProgressPreference = 'SilentlyContinue'
Write-Output "=== for: stopper kun Ollama sin llama-server (PID 13244), rorer IKKE zonos3 ==="
$p = Get-CimInstance Win32_Process -Filter "ProcessId=13244" -ErrorAction SilentlyContinue
if ($p) {
    Write-Output ("  comm: " + $p.CommandLine.Substring(0, [Math]::Min(90, $p.CommandLine.Length)))
    if ($p.CommandLine -match 'Ollama\\lib\\ollama\\llama-server') {
        Stop-Process -Id 13244 -Force -ErrorAction SilentlyContinue
        Start-Sleep -Seconds 3
        Write-Output "  stoppet"
    } else {
        Write-Output "  IKKE Ollama-runner - lar den staa!"
    }
} else {
    Write-Output "  PID 13244 finnes ikke lenger"
}
Write-Output ""
Write-Output "=== ollama: losser ut alle modeller ==="
& ollama ps 2>&1 | Out-String
Write-Output ""
Write-Output "=== VRAM etter ==="
& 'F:\nimay\bin\sycl\llama-cli.exe' --list-devices 2>&1 | Out-String
Write-Output ""
Write-Output "=== GPU-bruk per prosess (MB) ==="
$g = Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUProcessMemory -ErrorAction SilentlyContinue
$g | Where-Object { $_.DedicatedUsage -gt 50MB } | ForEach-Object {
    $id = 0
    $m = [regex]::Match($_.Name, 'pid_(\d+)_')
    if ($m.Success -and [int]::TryParse($m.Groups[1].Value, [ref]$id)) {
        $pp = Get-Process -Id $id -ErrorAction SilentlyContinue
        [pscustomobject]@{ PID=$id; Name=if($pp){$pp.ProcessName}else{'?'}; DedMB=[math]::Round($_.DedicatedUsage/1MB,0) }
    }
} | Sort-Object DedMB -Descending | Format-Table -AutoSize | Out-String
