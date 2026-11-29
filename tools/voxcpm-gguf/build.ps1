$ErrorActionPreference = 'Continue'
$src = 'F:\nimay\voxcpm-gguf\src\llama.cpp-omni'
$bld = 'F:\nimay\voxcpm-gguf\build-vulkan'

Write-Output "=== environment ==="
$env:PATH = "C:\VulkanSDK\1.4.363.0\Bin;" + $env:PATH
$env:VULKAN_SDK = 'C:\VulkanSDK\1.4.363.0'
cmd /c '"C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat" >nul 2>&1 && set' |
    ForEach-Object { if ($_ -match '^([^=]+)=(.*)$') { Set-Item -Path ("env:" + $matches[1]) -Value $matches[2] } }
Write-Output ("cl:      " + (Get-Command cl.exe -ErrorAction SilentlyContinue).Source)
Write-Output ("cmake:   " + (cmake --version | Select-Object -First 1))
Write-Output ("ninja:   " + (ninja --version))
Write-Output ("glslc:   " + (& C:\VulkanSDK\1.4.363.0\Bin\glslc.exe --version | Select-Object -First 1))
Write-Output ("VULKAN_SDK=" + $env:VULKAN_SDK)

Write-Output "=== patch CMakeLists (bench target) ==="
$cml = Join-Path $src 'tools\omni\CMakeLists.txt'
if (-not (Select-String -Path $cml -Pattern 'voxcpm2-bench' -SimpleMatch -Quiet)) {
    Add-Content -Path $cml -Value (Get-Content 'F:\nimay\voxcpm-gguf\tools\bench-append.cmake' -Raw) -Encoding UTF8
    Write-Output "appended bench target"
} else {
    Write-Output "bench target already present"
}
Copy-Item 'F:\nimay\voxcpm-gguf\tools\voxcpm2_bench.cpp' (Join-Path $src 'tools\omni\voxcpm2\voxcpm2_bench.cpp') -Force

Write-Output "=== configure ==="
$t = Get-Date
cmake -S $src -B $bld -G Ninja -DCMAKE_BUILD_TYPE=Release -DGGML_VULKAN=ON -DLLAMA_CURL=OFF -DLLAMA_BUILD_TESTS=OFF 2>&1
Write-Output ("configure exit=" + $LASTEXITCODE + " i " + [Math]::Round(((Get-Date) - $t).TotalSeconds, 1) + " s")

if ($LASTEXITCODE -eq 0) {
    Write-Output "=== build ==="
    $t = Get-Date
    cmake --build $bld -j 16 --target voxcpm2-cli voxcpm2-bench 2>&1
    Write-Output ("build exit=" + $LASTEXITCODE + " i " + [Math]::Round(((Get-Date) - $t).TotalSeconds, 1) + " s")
}

Write-Output "=== binaries ==="
Get-ChildItem (Join-Path $bld 'bin') -ErrorAction SilentlyContinue | Select-Object Name, Length, LastWriteTime | Format-Table -AutoSize
Write-Output "BUILD-DONE"
