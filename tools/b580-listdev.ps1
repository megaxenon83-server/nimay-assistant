$ProgressPreference = 'SilentlyContinue'
$bin = 'F:\nimay\bin\sycl'
Write-Output "=== F:\nimay\bin\sycl ==="
Get-ChildItem $bin | ForEach-Object {
    Write-Output ("{0,-40} {1,10:N1} MB" -f $_.Name, ($_.Length/1MB))
}
Write-Output ""
Write-Output "=== llama-cli --list-devices ==="
Push-Location $bin
$env:GGML_SYCL_DISABLE_OPT = "0"
& "$bin\llama-cli.exe" --list-devices 2>&1 | Out-String
Write-Output "[exit=$LASTEXITCODE]"
Pop-Location
