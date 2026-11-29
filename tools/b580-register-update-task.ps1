# Registrerer planlagt oppgave pa B580 med enkel principal (ingen S4U).
$ErrorActionPreference = 'Continue'
$TaskName = 'Nimay Auto Update'
$Script = 'F:\nimay\tools\update-from-github.ps1'
$tr = 'powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "{0}" -InstallDir F:\nimay\app -Restart' -f $Script

$action = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument ('-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "{0}" -InstallDir F:\nimay\app -Restart' -f $Script)
$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(2) -RepetitionInterval (New-TimeSpan -Minutes 30)
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 20)

Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue
try {
    Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Settings $settings `
        -User $env:USERNAME -RunLevel Highest -Force | Out-Null
    $t = Get-ScheduledTask -TaskName $TaskName
    $i = Get-ScheduledTaskInfo -TaskName $TaskName
    Write-Output ("OK: {0} | status {1} | neste {2}" -f $t.TaskName, $t.State, $i.NextRunTime)
} catch {
    Write-Output ("FEIL: {0}" -f $_.Exception.Message)
    # fallback: XML-basert registrering
    $xml = @"
<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.4" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo><Description>Oppdaterer Nimay fra GitHub</Description></RegistrationInfo>
  <Triggers><TimeTrigger><Repetition><Interval>PT30M</Interval></Repetition><StartBoundary>2026-11-29T02:10:00</StartBoundary></TimeTrigger></Triggers>
  <Principals><Principal id="Author"><UserId>$env:USERNAME</UserId><LogonType>InteractiveToken</LogonType><RunLevel>HighestAvailable</RunLevel></Principal></Principals>
  <Settings><MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy><StartWhenAvailable>true</StartWhenAvailable></Settings>
  <Actions Context="Author"><Exec><Command>powershell.exe</Command><Arguments>-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "$Script" -InstallDir F:\nimay\app -Restart</Arguments></Exec></Actions>
</Task>
"@
    $path = 'F:\nimay\tools\nimay-update-task.xml'
    [IO.File]::WriteAllText($path, $xml, [Text.Encoding]::Unicode)
    $r = schtasks /Create /TN $TaskName /XML $path /F 2>&1
    Write-Output ("fallback: {0}" -f ($r -join ' '))
}
