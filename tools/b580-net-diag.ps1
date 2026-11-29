# Nettverksdiagnose for Nimay pa B580
$ErrorActionPreference = 'Continue'
Write-Output "=== IP-adresser ==="
Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.IPAddress -notlike '127.*' } |
    Select-Object InterfaceAlias, IPAddress, PrefixLength | Format-Table -AutoSize

Write-Output "=== nettverksprofil ==="
Get-NetConnectionProfile | Select-Object InterfaceAlias, NetworkCategory, IPv4Connectivity | Format-Table -AutoSize

Write-Output "=== lytter 8088 ==="
Get-NetTCPConnection -LocalPort 8088 -State Listen -ErrorAction SilentlyContinue |
    Select-Object LocalAddress, LocalPort, OwningProcess | Format-Table -AutoSize

Write-Output "=== brannmurregler ==="
Get-NetFirewallRule -DisplayName 'Nimay*' -ErrorAction SilentlyContinue |
    Select-Object DisplayName, Enabled, Direction, Action, Profile | Format-Table -AutoSize

Write-Output "=== brannmurprofiler ==="
Get-NetFirewallProfile | Select-Object Name, Enabled, DefaultInboundAction | Format-Table -AutoSize

Write-Output "=== lokal test ==="
try { "127.0.0.1: " + (Invoke-WebRequest -Uri 'http://127.0.0.1:8088/api/health' -UseBasicParsing -TimeoutSec 5).StatusCode } catch { "127.0.0.1 feil: $($_.Exception.Message)" }
try { "192.168.50.3: " + (Invoke-WebRequest -Uri 'http://192.168.50.3:8088/api/health' -UseBasicParsing -TimeoutSec 5).StatusCode } catch { "192.168.50.3 feil: $($_.Exception.Message)" }
