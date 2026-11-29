# Hvilke språkmodeller finnes på B580, og hvor raske er de?
$ErrorActionPreference = 'Continue'
Write-Output "=== modeller ==="
try {
    $tags = Invoke-RestMethod 'http://127.0.0.1:11434/api/tags' -TimeoutSec 10
    $tags.models | ForEach-Object { "{0,-28} {1,6:N1} GB" -f $_.name, ($_.size / 1GB) }
} catch { Write-Output "ollama svarer ikke: $($_.Exception.Message)" }

Write-Output "=== enkel test (gpt-oss:20b) ==="
try {
    $body = @{ model = 'gpt-oss:20b'; prompt = 'Svar med ett ord: hva er hovedstaden i Norge?'; stream = $false } | ConvertTo-Json
    $sw = [Diagnostics.Stopwatch]::StartNew()
    $r = Invoke-RestMethod 'http://127.0.0.1:11434/api/generate' -Method POST -ContentType 'application/json' -Body $body -TimeoutSec 120
    $sw.Stop()
    Write-Output ("svar: {0}" -f $r.response.Trim())
    Write-Output ("tid: {0:N2} s" -f $sw.Elapsed.TotalSeconds)
} catch { Write-Output "test feilet: $($_.Exception.Message)" }
