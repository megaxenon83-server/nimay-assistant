# Laster ned kandidatmodeller sekvensielt. Robust: en modell om gangen, egen logg.
$ErrorActionPreference = 'Continue'
$dir = 'F:\nimay\bench'
New-Item -ItemType Directory -Force -Path $dir | Out-Null
$log = Join-Path $dir 'pull.log'

function Log($m) {
    Add-Content -Path $log -Value ("[{0}] {1}" -f (Get-Date -Format 'HH:mm:ss'), $m) -Encoding UTF8
}

$models = @('gemma4:e2b', 'phi4-mini:latest', 'qwen3.5:2b', 'gemma4:e4b')

Log "start"
foreach ($m in $models) {
    $safe = ($m -replace '[:/]', '_')
    $out = Join-Path $dir ("pull-$safe.out")
    $err = Join-Path $dir ("pull-$safe.err")
    Log "starter $m"
    $p = Start-Process -FilePath 'ollama' -ArgumentList 'pull', $m -PassThru -WindowStyle Hidden `
        -RedirectStandardOutput $out -RedirectStandardError $err
    $p.WaitForExit()
    if ($p.ExitCode -eq 0) {
        Log "OK $m"
    } else {
        $tail = (Get-Content $err -Tail 2 -ErrorAction SilentlyContinue) -join ' '
        Log ("FEIL {0}: {1}" -f $m, $tail)
    }
}
Log "ferdig"
