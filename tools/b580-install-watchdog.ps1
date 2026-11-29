# Sjekker Nimay-tjeneren hvert 5. minutt og starter den hvis den er nede.
# Legges som egen planlagt oppgave, slik at en krasjet tjener kommer tilbake
# uten at noen mater den manuelt.
$ErrorActionPreference = 'Continue'
$TaskName = 'Nimay Watchdog'
$Checker = 'F:\nimay\tools\nimay-watchdog.ps1'

$body = @'
$port = 8088
$up = $false
try {
    $r = Invoke-WebRequest -Uri "http://127.0.0.1:$port/api/health" -UseBasicParsing -TimeoutSec 5
    $up = ($r.StatusCode -eq 200)
} catch { $up = $false }

if (-not $up) {
    Add-Content -Path 'F:\nimay\app\watchdog.log' -Value ("[{0}] tjener nede - starter" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'))
    schtasks /Run /TN "Nimay Server" 2>&1 | Out-Null
} else {
    # logg bare hvert 12. minutt for a unnga stoy
    if ((Get-Date).Minute % 12 -eq 0) {
        Add-Content -Path 'F:\nimay\app\watchdog.log' -Value ("[{0}] ok" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'))
    }
}
'@
[IO.File]::WriteAllText($Checker, $body, (New-Object Text.UTF8Encoding($false)))

$action = New-ScheduledTaskAction -Execute 'powershell.exe' `
    -Argument ('-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "{0}"' -f $Checker)
$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) `
    -RepetitionInterval (New-TimeSpan -Minutes 5)
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 5)

Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue
Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Settings $settings `
    -User $env:USERNAME -RunLevel Highest -Force | Out-Null
Write-Output "watchdog registrert"

# start tjeneren na hvis den er nede
$up = $false
try { $r = Invoke-WebRequest -Uri 'http://127.0.0.1:8088/api/health' -UseBasicParsing -TimeoutSec 5; $up = ($r.StatusCode -eq 200) } catch { }
if (-not $up) {
    schtasks /Run /TN "Nimay Server" 2>&1 | Out-Null
    Write-Output "tjener var nede - startet"
} else {
    Write-Output "tjener kjorer allerede"
}
