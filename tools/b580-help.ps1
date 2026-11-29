$ProgressPreference = 'SilentlyContinue'
$bin = 'F:\nimay\bin\sycl'
Push-Location $bin
Write-Output "=== llama-server --version ==="
& "$bin\llama-server.exe" --version 2>&1 | Out-String
Write-Output ""
Write-Output "=== sentrale flagg ==="
$h = & "$bin\llama-server.exe" --help 2>&1 | Out-String
$h -split "`n" | Where-Object {
    $_ -match '^\s*(-ngl|--n-gpu-layers|-c,|--ctx-size|-fa|--flash-attn|--jinja|-np,|--parallel|--no-warmup|--host|--port|-t,|--threads|-b,|--batch-size|-ub|--cache-type-k|--reasoning|--chat-template-kwargs|--temp|--no-mmap|--mlock|--device|--list-devices)'
} | ForEach-Object { Write-Output $_.TrimEnd() }
Pop-Location
