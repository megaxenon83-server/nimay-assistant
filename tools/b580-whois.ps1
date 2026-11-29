$ProgressPreference = 'SilentlyContinue'
Write-Output "=== PID 13244 command line + start time ==="
Get-CimInstance Win32_Process -Filter "ProcessId=13244" | Select-Object ProcessId, ParentProcessId, CreationDate, CommandLine | Format-List | Out-String
Write-Output ""
Write-Output "=== PID 7596 (zonos3-server) ==="
Get-CimInstance Win32_Process -Filter "ProcessId=7596" | Select-Object ProcessId, ParentProcessId, CreationDate, CommandLine | Format-List | Out-String
Write-Output ""
Write-Output "=== listening ports ==="
Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue | Where-Object { $_.LocalPort -in 8080,8081,11434,1920,1921,5000,8000,8888 } | Select-Object LocalAddress,LocalPort,OwningProcess | Format-Table -AutoSize | Out-String
Write-Output "=== all Listen ports with process names (llama/python) ==="
Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue | ForEach-Object {
    $p = Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue
    if ($p -and $p.ProcessName -match 'llama|zonos|python|ollama') {
        [pscustomobject]@{Port=$_.LocalPort; Proc=$p.ProcessName; Pid=$p.Id}
    }
} | Sort-Object Port | Format-Table -AutoSize | Out-String
