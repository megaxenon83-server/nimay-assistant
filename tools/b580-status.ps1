# Full status for B580: versjon, tjeneste, modell, hjerne og siste oppdatering
$ErrorActionPreference = 'Continue'
$sc = Join-Path $env:WINDIR 'System32\sc.exe'

Write-Output "=== versjon ==="
Get-Content 'F:\nimay\app\version.txt' -Raw

Write-Output "=== tjeneste ==="
$s = Get-Service NimayServer -ErrorAction SilentlyContinue
Write-Output ("{0} | {1} | {2}" -f $s.Name, $s.Status, $s.StartType)

Write-Output "=== helse ==="
try { (Invoke-RestMethod 'http://127.0.0.1:8088/api/health' -TimeoutSec 8) | ConvertTo-Json -Compress }
catch { "helse feilet: $($_.Exception.Message)" }

Write-Output "=== hjerne ==="
try {
    $login = Invoke-RestMethod 'http://127.0.0.1:8088/api/login' -Method POST -ContentType 'application/json' `
        -Body '{"navn":"eier","pin":"9912"}' -TimeoutSec 10
    $h = @{ Authorization = "Bearer $($login.token)" }
    $b = Invoke-RestMethod 'http://127.0.0.1:8088/api/brain' -Headers $h -TimeoutSec 15
    "modell: $($b.modell) | tilgjengelig: $($b.tilgjengelig) | antall modeller: $(($b.modeller | Measure-Object).Count)"
    "handleliste: $($b.familie.handleliste -join ', ')"
} catch { "hjerne feilet: $($_.Exception.Message)" }

Write-Output "=== siste oppdatering ==="
Get-Content 'F:\nimay\app\update.log' -Tail 4 -ErrorAction SilentlyContinue

Write-Output "=== planlagt oppdatering ==="
$t = Get-ScheduledTask -TaskName 'Nimay Auto Update' -ErrorAction SilentlyContinue
if ($t) {
    $i = Get-ScheduledTaskInfo -TaskName 'Nimay Auto Update'
    "state=$($t.State) sist=$($i.LastRunTime) resultat=$($i.LastTaskResult) neste=$($i.NextRunTime)"
} else { "ingen oppgave" }

Write-Output "=== GPU-bruk ==="
$total = (Get-Counter '\GPU Adapter Memory(*)\Dedicated Usage' -ErrorAction SilentlyContinue).CounterSamples |
    Measure-Object -Property CookedValue -Sum
if ($total) { "dedikert: {0:N0} MB" -f ($total.Sum / 1MB) }
