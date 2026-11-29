# Kjorer benken pa nytt og venter til den er ferdig
$ErrorActionPreference = 'Continue'
Remove-Item 'F:\nimay\bench\results.json' -Force -ErrorAction SilentlyContinue
schtasks /Run /TN 'Nimay Bench' 2>&1 | Out-Null
Write-Output "benk startet, venter ..."

for ($i = 0; $i -lt 60; $i++) {
    Start-Sleep -Seconds 10
    if (Test-Path 'F:\nimay\bench\results.json') {
        $t = Get-Item 'F:\nimay\bench\results.json'
        if ($t.LastWriteTime -gt (Get-Date).AddMinutes(-3)) { break }
    }
}

Write-Output "=== bench.log ==="
Get-Content 'F:\nimay\bench\bench.log' -Tail 16 -ErrorAction SilentlyContinue
