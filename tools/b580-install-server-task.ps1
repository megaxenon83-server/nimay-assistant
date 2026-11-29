# Registrerer Nimay-tjeneren som oppstartsoppgave pa B580 (via cmd med logg).
$ErrorActionPreference = 'Continue'
$TaskName = 'Nimay Server'
$Cmd = 'F:\nimay\start-server.cmd'

if (-not (Test-Path $Cmd)) { throw "Mangler $Cmd" }

$action = New-ScheduledTaskAction -Execute 'cmd.exe' -Argument ('/c "{0}"' -f $Cmd) -WorkingDirectory 'F:\nimay\app'
$trigger = New-ScheduledTaskTrigger -AtLogOn
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit ([TimeSpan]::Zero) `
    -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries

Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue
Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Settings $settings `
    -User $env:USERNAME -RunLevel Highest -Force | Out-Null
Write-Output "oppgave registrert"

schtasks /End /TN $TaskName 2>&1 | Out-Null
Start-Sleep -Seconds 1
schtasks /Run /TN $TaskName 2>&1 | Out-Null
Write-Output "oppgave startet"
Start-Sleep -Seconds 3
Get-ScheduledTask -TaskName $TaskName | Select-Object TaskName, State | Format-List
