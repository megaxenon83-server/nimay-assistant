# Status for Nimay-tjenesten
$ErrorActionPreference = 'Continue'
$s = Get-Service -Name 'NimayServer' -ErrorAction SilentlyContinue
if ($s) { Write-Output ("tjeneste: {0} | {1} | autostart: {2}" -f $s.Name, $s.Status, $s.StartType) } else { Write-Output "tjenesten finnes ikke" }
$sc = Join-Path $env:WINDIR 'System32\sc.exe'
$x = & $sc qc NimayServer 2>&1 | Select-String -Pattern 'START_TYPE'
if ($x) { Write-Output $x.Line.Trim() }
Write-Output ("python-prosesser: {0}" -f (Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -like '*voice_server*' } | Measure-Object).Count)
