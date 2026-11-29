# Starter Nimay-trayen i den innloggede skrivebordssesjonen (ikke i SSH-sesjonen).
$ErrorActionPreference = 'Continue'
$task = 'Nimay Tray Start'
$script = 'F:\nimay\app\NimayTray.ps1'

Unregister-ScheduledTask -TaskName $task -Confirm:$false -ErrorAction SilentlyContinue
$action = New-ScheduledTaskAction -Execute 'powershell.exe' `
    -Argument ('-WindowStyle Hidden -ExecutionPolicy Bypass -File "{0}"' -f $script) `
    -WorkingDirectory 'F:\nimay\app'
$principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Highest
Register-ScheduledTask -TaskName $task -Action $action -Principal $principal -Force | Out-Null
Write-Output "oppgave opprettet for $env:USERNAME"

schtasks /Run /TN $task 2>&1 | Out-Null
Start-Sleep -Seconds 8

$p = Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*NimayTray*' }
if ($p) {
    Write-Output ("tray kjorer: pid {0}" -f ($p.ProcessId -join ','))
} else {
    Write-Output "tray startet ikke"
}

$log = Join-Path $env:LOCALAPPDATA 'Nimay\tray.log'
if (Test-Path $log) { Write-Output "=== tray.log ==="; Get-Content $log -Tail 6 } else { Write-Output "ingen tray.log" }
