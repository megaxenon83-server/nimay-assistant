# Sjekker om trayen kan vises pa B580: innloggingssesjoner, prosess, oppstartssnarvei, logg
$ErrorActionPreference = 'Continue'
Write-Output "=== innloggingssesjoner ==="
qwinsta 2>&1 | Select-Object -First 8
Write-Output "=== tray-prosess ==="
$p = Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*NimayTray*' }
if ($p) { $p | Select-Object ProcessId, @{n='cmd';e={$_.CommandLine.Substring(0,[Math]::Min(80,$_.CommandLine.Length))}} | Format-List } else { "ingen NimayTray kjorer" }
Write-Output "=== oppstartssnarvei ==="
$lnk = Join-Path ([Environment]::GetFolderPath('Startup')) 'Nimay Tray.lnk'
if (Test-Path $lnk) { "finnes: $lnk" } else { "MANGLER: $lnk" }
Write-Output "=== tray-logg ==="
$log = Join-Path $env:LOCALAPPDATA 'Nimay\tray.log'
if (Test-Path $log) { Get-Content $log -Tail 6 } else { "ingen logg enna" }
Write-Output "=== python-tjeneste ==="
(Get-Service NimayServer -ErrorAction SilentlyContinue).Status
