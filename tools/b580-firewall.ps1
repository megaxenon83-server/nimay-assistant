# Apner port 8088 i brannmuren pa B580 slik at telefonen og andre maskiner nar tjeneren.
$ErrorActionPreference = 'Continue'
$rule = 'Nimay Server (8088)'

netsh advfirewall firewall delete rule name="$rule" 2>&1 | Out-Null
netsh advfirewall firewall add rule name="$rule" dir=in action=allow protocol=TCP localport=8088 profile=private 2>&1
netsh advfirewall firewall add rule name="$rule (domene)" dir=in action=allow protocol=TCP localport=8088 profile=domain 2>&1

Write-Output "=== regel ==="
netsh advfirewall firewall show rule name="$rule" | Select-String -Pattern 'Rule Name|Enabled|Direction|LocalPort|Profiles' | ForEach-Object { $_.Line.Trim() }
