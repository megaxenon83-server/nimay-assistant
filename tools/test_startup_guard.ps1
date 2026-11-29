# Tester at en ekstra tjener nekter a starte nar Nimay allerede kjorer.
$ErrorActionPreference = 'Continue'
$py = 'C:\Prosjekter\nimay-assistant\envs\voice\Scripts\python.exe'
$root = 'C:\Prosjekter\nimay-assistant'
$port = 4088

Push-Location $root
Write-Output "=== starter forste instans pa $port ==="
$p = Start-Process -FilePath $py -ArgumentList '-m', 'nimay.voice_server', '--port', "$port", '--preload' `
    -WorkingDirectory $root -WindowStyle Hidden -PassThru `
    -RedirectStandardOutput "$env:TEMP\nimay-first.log" -RedirectStandardError "$env:TEMP\nimay-first.err"

$ok = $false
for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep -Seconds 3
    try { $h = Invoke-RestMethod "http://127.0.0.1:$port/api/health" -TimeoutSec 4; $ok = $true; break } catch { }
}
Write-Output ("forste instans svarer: {0} (pid {1})" -f $ok, $p.Id)

Write-Output "=== prover en ekstra instans (skal nekte) ==="
$out = & $py -m nimay.voice_server --port $port 2>&1
$out | Select-Object -First 6
Write-Output ("exit-kode: {0} (2 = riktig)" -f $LASTEXITCODE)

Write-Output "=== rydder ==="
Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue
Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'python.exe' -and $_.CommandLine -like '*voice_server*--port 4088*' } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
Pop-Location
