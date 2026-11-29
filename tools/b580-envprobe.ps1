$ProgressPreference = 'SilentlyContinue'
$ErrorActionPreference = 'Continue'

function Probe($name, $cmd) {
    $c = Get-Command $cmd -ErrorAction SilentlyContinue
    if ($c) {
        $v = "?"
        try { $v = (& $cmd --version 2>&1 | Select-Object -First 1) } catch { $v = "err" }
        Write-Output ("{0,-14} OK   {1}   {2}" -f $name, $c.Source, $v)
    } else {
        Write-Output ("{0,-14} MISSING" -f $name)
    }
}

Write-Output "=== PATH tools ==="
Probe "git"   "git"
Probe "cmake" "cmake"
Probe "ninja" "ninja"
Probe "python" "python"
Probe "py"     "py"
Probe "hf"     "hf"
Probe "huggingface-cli" "huggingface-cli"
Probe "curl"   "curl"
Probe "icx"    "icx"
Probe "dpcpp"  "dpcpp"
Probe "icx-cl" "icx-cl"
Probe "cl"     "cl"
Probe "nvidia-smi" "nvidia-smi"
Probe "7z"     "7z"
Probe "tar"    "tar"
Probe "git-lfs" "git-lfs"

Write-Output ""
Write-Output "=== oneAPI install dirs ==="
foreach ($p in @('C:\Program Files (x86)\Intel\oneAPI','C:\Program Files\Intel\oneAPI')) {
    if (Test-Path $p) {
        Write-Output "FOUND: $p"
        Get-ChildItem $p -Directory -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Name | ForEach-Object { Write-Output "   comp: $_" }
        if (Test-Path "$p\setvars.bat") { Write-Output "   setvars.bat: yes" }
    } else { Write-Output "no: $p" }
}

Write-Output ""
Write-Output "=== Intel GPU / Level Zero ==="
foreach ($f in @('C:\Windows\System32\ze_loader.dll','C:\Windows\System32\ze_intel_gpu.dll','C:\Windows\System32\vulkan-1.dll')) {
    if (Test-Path $f) { Write-Output ("OK   {0}  {1}" -f $f, (Get-Item $f).VersionInfo.FileVersion) } else { Write-Output "MISS $f" }
}
Get-ChildItem 'C:\Windows\System32' -Filter 'ze_*.dll' -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Name

Write-Output ""
Write-Output "=== Visual Studio ==="
$vswhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
if (Test-Path $vswhere) {
    & $vswhere -latest -products * -property installationPath
    & $vswhere -latest -products * -property displayName
} else { Write-Output "vswhere MISSING" }

Write-Output ""
Write-Output "=== Vulkan SDK ==="
Write-Output "VULKAN_SDK=$env:VULKAN_SDK"
foreach ($p in @('C:\VulkanSDK')) { if (Test-Path $p) { Get-ChildItem $p -Directory | Select-Object -ExpandProperty FullName } }

Write-Output ""
Write-Output "=== OS / RAM ==="
$os = Get-CimInstance Win32_OperatingSystem
Write-Output ("{0} build {1}" -f $os.Caption, $os.BuildNumber)
Write-Output ("RAM GB: {0:N1}" -f ($os.TotalVisibleMemorySize/1MB))
Write-Output ("Free RAM GB: {0:N1}" -f ($os.FreePhysicalMemory/1MB))

Write-Output ""
Write-Output "=== F:\nimay existing ==="
Get-ChildItem F:\nimay -Directory -ErrorAction SilentlyContinue | ForEach-Object { Write-Output ("{0}  {1:N1} GB" -f $_.Name, ((Get-ChildItem $_.FullName -Recurse -File -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum/1GB)) }
Write-Output "--- F:\nimay\hf tree (top 2 levels) ---"
Get-ChildItem F:\nimay\hf -Directory -ErrorAction SilentlyContinue | Select-Object -ExpandProperty FullName
