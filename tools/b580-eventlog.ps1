# Leser systemloggen for NimayServer
$ErrorActionPreference = 'Continue'
Write-Output "=== Application / PythonService ==="
Get-WinEvent -FilterHashtable @{ LogName = 'Application'; ProviderName = 'PythonService' } -MaxEvents 5 -ErrorAction SilentlyContinue |
    Select-Object TimeCreated, @{n = 'msg'; e = { $_.Message.Substring(0, [Math]::Min(300, $_.Message.Length)) } } |
    Format-List
Write-Output "=== System / Service Control Manager (NimayServer) ==="
Get-WinEvent -FilterHashtable @{ LogName = 'System'; ProviderName = 'Service Control Manager' } -MaxEvents 30 -ErrorAction SilentlyContinue |
    Where-Object { $_.Message -match 'Nimay' } | Select-Object -First 4 |
    Select-Object TimeCreated, @{n = 'msg'; e = { $_.Message.Substring(0, [Math]::Min(300, $_.Message.Length)) } } |
    Format-List
