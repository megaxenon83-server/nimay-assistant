# Status for oppgavene pa B580
$ErrorActionPreference = 'Continue'
Write-Output "=== oppgaver ==="
foreach ($t in @('Nimay Bench', 'Nimay Pull Models', 'NimayServer')) {
    $i = Get-ScheduledTaskInfo -TaskName $t -ErrorAction SilentlyContinue
    $s = Get-ScheduledTask -TaskName $t -ErrorAction SilentlyContinue
    if ($s) {
        "{0,-20} state={1,-10} sist={2} resultat={3}" -f $t, $s.State, $i.LastRunTime, $i.LastTaskResult
    } else {
        "{0,-20} finnes ikke" -f $t
    }
}

Write-Output "=== bench.err ==="
Get-Content 'F:\nimay\bench\bench.err' -Tail 6 -ErrorAction SilentlyContinue
Write-Output "=== bench.log (siste) ==="
Get-Content 'F:\nimay\bench\bench.log' -Tail 8 -ErrorAction SilentlyContinue
Write-Output "=== results-filer ==="
Get-ChildItem 'F:\nimay\bench' -Filter 'results*' -ErrorAction SilentlyContinue | Select-Object Name, Length, LastWriteTime

Write-Output "=== modellnedlasting ==="
Get-Content 'F:\nimay\bench\pull.log' -Tail 6 -ErrorAction SilentlyContinue
Write-Output "=== hvilke modeller finnes ==="
& 'C:\Users\Megaxenon\AppData\Local\Programs\Ollama\ollama.exe' list 2>&1 | Select-Object -First 12
