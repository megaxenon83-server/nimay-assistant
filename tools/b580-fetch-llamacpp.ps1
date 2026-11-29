$ProgressPreference = 'SilentlyContinue'
$ErrorActionPreference = 'Continue'
$base = 'F:\nimay'
New-Item -ItemType Directory -Force -Path "$base\dl", "$base\bin" | Out-Null

Write-Output "=== [1/3] clone llama.cpp ==="
if (Test-Path "$base\llama.cpp\.git") {
    Write-Output "repo finnes, henter oppdatering"
    git -C "$base\llama.cpp" fetch --depth 1 origin master 2>&1 | Out-String
} else {
    git clone --depth 1 https://github.com/ggml-org/llama.cpp "$base\llama.cpp" 2>&1 | Out-String
}
$sha = git -C "$base\llama.cpp" rev-parse HEAD 2>&1
Write-Output "llama.cpp HEAD = $sha"
git -C "$base\llama.cpp" log -1 --format='%H %ci %s' 2>&1
Write-Output ""

Write-Output "=== [2/3] laste ned Windows-binærer b12843 ==="
$tag = 'b12843'
$files = @(
  "llama-$tag-bin-win-sycl-x64.zip",
  "llama-$tag-bin-win-vulkan-x64.zip"
)
foreach ($f in $files) {
    $dest = "$base\dl\$f"
    if ((Test-Path $dest) -and ((Get-Item $dest).Length -gt 1000000)) {
        Write-Output "SKIP (finnes): $f  $([math]::Round((Get-Item $dest).Length/1MB,1)) MB"
        continue
    }
    $url = "https://github.com/ggml-org/llama.cpp/releases/download/$tag/$f"
    Write-Output "GET $url"
    $t0 = Get-Date
    & curl.exe -L --fail --retry 3 --retry-delay 5 -o $dest $url 2>&1 | Out-String
    $rc = $LASTEXITCODE
    $dt = (Get-Date) - $t0
    if (Test-Path $dest) {
        Write-Output ("  rc={0}  {1:N1} MB  {2:N1}s" -f $rc, ((Get-Item $dest).Length/1MB), $dt.TotalSeconds)
    } else { Write-Output "  rc=$rc  FIL MANGLER" }
    Get-FileHash $dest -Algorithm SHA256 -ErrorAction SilentlyContinue | ForEach-Object { Write-Output ("  sha256 " + $_.Hash) }
}
Write-Output ""

Write-Output "=== [3/3] pakke ut ==="
foreach ($f in $files) {
    $dest = "$base\dl\$f"
    $name = $f -replace '^llama-b12843-bin-win-' -replace '-x64\.zip$'
    $target = "$base\bin\$name"
    if (-not (Test-Path $dest)) { Write-Output "mangler $dest"; continue }
    if (Test-Path $target) { Remove-Item -Recurse -Force $target }
    New-Item -ItemType Directory -Force -Path $target | Out-Null
    Expand-Archive -LiteralPath $dest -DestinationPath $target -Force
    Write-Output "utpakket -> $target"
    Get-ChildItem $target -Filter '*.exe' | Select-Object -ExpandProperty Name | ForEach-Object { Write-Output "   $_" }
    Get-ChildItem $target -Filter '*.dll' | Select-Object -ExpandProperty Name | ForEach-Object { Write-Output "   dll: $_" }
}
Write-Output ""
Write-Output "=== FERDIG ==="
