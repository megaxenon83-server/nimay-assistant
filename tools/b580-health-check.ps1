# Er tjenesten oppe etter restart?
$ErrorActionPreference = 'Continue'
$s = Get-Service NimayServer -ErrorAction SilentlyContinue
Write-Output ("tjeneste: {0}" -f $s.Status)
Write-Output "=== lytter 8088? ==="
(Get-NetTCPConnection -LocalPort 8088 -State Listen -ErrorAction SilentlyContinue |
    Select-Object LocalAddress, OwningProcess | Format-Table -AutoSize | Out-String).Trim()
Write-Output "=== server.out.log (siste 20) ==="
Get-Content 'F:\nimay\app\server.out.log' -Tail 20 -ErrorAction SilentlyContinue
