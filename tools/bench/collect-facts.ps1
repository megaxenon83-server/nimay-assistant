$ProgressPreference = 'SilentlyContinue'
Write-Output "=== SHA256 for nedlastede binarpakker ==="
Get-Content 'F:\nimay\tools\b580-fetch-llamacpp.log' | Where-Object { $_ -match 'sha256' } | ForEach-Object { Write-Output $_ }
Write-Output ""
Write-Output "=== head av fetch-logg ==="
Get-Content 'F:\nimay\tools\b580-fetch-llamacpp.log' | Where-Object { $_ -match 'HEAD =|llama.cpp HEAD|rc=|GET ' } | Select-Object -First 12 | ForEach-Object { Write-Output $_ }
Write-Output ""
Write-Output "=== versjoner ==="
& git -C 'F:\nimay\llama.cpp' log -1 --format='%H %ci %s' 2>&1 | Out-String
Write-Output ("vulkan-bin mappe finnes: " + (Test-Path 'F:\nimay\bin\vulkan\llama-server.exe'))
Write-Output ""
Write-Output "=== sycl-ls ==="
& 'F:\nimay\bin\sycl\sycl-ls.exe' 2>&1 | Out-String
Write-Output "=== GPU-driver ==="
Get-CimInstance Win32_VideoController | ForEach-Object { Write-Output ("{0} | driver {1} | dato {2}" -f $_.Name, $_.DriverVersion, $_.DriverDate) }
Write-Output ""
Write-Output "=== total installasjonsstorrelse ==="
foreach ($d in @('F:\nimay\bin','F:\nimay\models','F:\nimay\llama.cpp','F:\nimay\bench')) {
    $s = (Get-ChildItem $d -Recurse -File -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum
    Write-Output ("{0,-24} {1,8:N2} GB" -f $d, ($s/1GB))
}
