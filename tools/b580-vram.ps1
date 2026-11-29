$ProgressPreference = 'SilentlyContinue'
$bin = 'F:\nimay\bin\sycl'
Write-Output "=== sycl-ls ==="
& "$bin\sycl-ls.exe" 2>&1 | Out-String
Write-Output ""
Write-Output "=== GPU dedicated memory per process (MB) ==="
$g = Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUProcessMemory -ErrorAction SilentlyContinue
$rows = @()
foreach ($r in $g) {
    $lib = $r.Name -replace '^.*pid_(\d+)_.*$', '$1'
    $pid_ = 0
    if ([int]::TryParse($lib, [ref]$pid_)) {
        $p = Get-Process -Id $pid_ -ErrorAction SilentlyContinue
        $pname = if ($p) { $p.ProcessName } else { '?' }
        $rows += [pscustomobject]@{
            PID = $pid_
            Name = $pname
            DedicatedMB = [math]::Round($r.DedicatedUsage/1MB,1)
            SharedMB = [math]::Round($r.SharedUsage/1MB,1)
        }
    }
}
$rows | Sort-Object DedicatedMB -Descending | Select-Object -First 20 | Format-Table -AutoSize | Out-String
Write-Output ""
Write-Output "=== named GPU engine utilization (all instances, top) ==="
$e = Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine -ErrorAction SilentlyContinue
$e | Where-Object { $_.Name -like '*engtype_3D*' } | Sort-Object UtilizationPercentage -Descending | Select-Object -First 8 Name,UtilizationPercentage | Format-Table -AutoSize | Out-String
Write-Output ""
Write-Output "=== candidate processes ==="
Get-Process | Where-Object { $_.ProcessName -match 'ollama|llama|python|zonos|lmstudio|koboldcpp|jan|node|Ollama' } |
    Select-Object ProcessName, Id, @{n='WS_MB';e={[math]::Round($_.WorkingSet64/1MB,0)}} |
    Sort-Object WS_MB -Descending | Format-Table -AutoSize | Out-String
