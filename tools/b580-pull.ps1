# Laster ned kandidatmodeller for Nimay-benken. Logger til F:\nimay\bench\pull.log
# Kjores som bakgrunnsprosess slik at den ikke blokkerer andre oppgaver.
$ErrorActionPreference = 'Continue'
$dir = 'F:\nimay\bench'
New-Item -ItemType Directory -Force -Path $dir | Out-Null
$log = Join-Path $dir 'pull.log'

function Log($m) {
    $line = "[{0}] {1}" -f (Get-Date -Format 'HH:mm:ss'), $m
    Add-Content -Path $log -Value $line
}

$candidates = @(
    'qwen3.5:4b',
    'gemma4:e2b',
    'gemma4:e4b',
    'gemma3:4b',
    'qwen3.5:9b',
    'phi4-mini:latest'
)

Log "starter nedlasting av kandidater"
foreach ($m in $candidates) {
    Log "prover $m"
    $out = & ollama pull $m 2>&1 | Out-String
    if ($LASTEXITCODE -eq 0) {
        Log "OK $m"
    } else {
        Log ("FEIL {0}: {1}" -f $m, ($out -split "`n" | Select-Object -Last 1))
    }
}
Log "ferdig"
& ollama list 2>&1 | Out-File -FilePath (Join-Path $dir 'models.txt') -Encoding UTF8
