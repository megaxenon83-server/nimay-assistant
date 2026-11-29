# ZONOS3-Mini server (ggml/Vulkan, Arc B580) - start / restart i en kommando.
#
# Bruk (fra prosjektrota paa Windows-maskinen):
#   python tools\rwin.py b580 --script C:\Prosjekter\nimay-assistant\tools\zonos3-up.ps1
#
# Skriptet:
#   1. stopper en eventuell gammel zonos3-server
#   2. starter en ny via WMI (Win32_Process.Create) -> helt losrevet, overlever at SSH-okta avsluttes,
#      og arver ingen filhandles (derfor kan skriptet kjores om og om igjen)
#   3. skriver logg til F:\nimay\zonos3\logs\server-<tidsstempel>.log og peker LATEST.txt dit
#
# Serveren svarer paa http://127.0.0.1:1919  (health: /v2/health).

$ErrorActionPreference = 'Continue'
$root  = 'F:\nimay\zonos3\servers\ggml'
$bld   = "$root\build-vulkan"
$logs  = 'F:\nimay\zonos3\logs'
$exe   = "$bld\zonos3-server.exe"
$gguf  = "$root\gguf\backbone-ptq.gguf"
$voices = 'F:\nimay\zonos3\assets\default_voices'
New-Item -ItemType Directory -Force $logs | Out-Null

# --- ffmpeg: WinGet-shimmen paa PATH er et brukket reparse point (Windows error 448),
#     saa vi bruker en lokal kopi og peker ZONOS3_FFMPEG paa den. Trengs for kloning fra lydfil.
$realFfmpeg  = 'C:\Users\Megaxenon\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin\ffmpeg.exe'
$localFfmpeg = 'F:\nimay\tools\ffmpeg.exe'
if (-not (Test-Path $localFfmpeg) -and (Test-Path $realFfmpeg)) { Copy-Item $realFfmpeg $localFfmpeg -Force }

# --- 1) stopp gammel instans
$old = Get-Process 'zonos3-server' -ErrorAction SilentlyContinue
if ($old) {
    $ids = ($old | ForEach-Object { $_.Id }) -join ','
    $old | Stop-Process -Force
    Start-Sleep -Seconds 2
    Write-Output "stoppet gammel server: $ids"
}

# --- 2) start losrevet via WMI
$ts  = Get-Date -Format 'yyyyMMdd-HHmmss'
$log = Join-Path $logs "server-$ts.log"
$inner = 'cmd /c set "PATH=' + $bld + '\bin;%PATH%"' +
         ' && set "ZONOS3_FFMPEG=' + $localFfmpeg + '"' +
         ' && "' + $exe + '" "' + $gguf + '" --gpu --port 1919' +
         ' --tts-default-voices-dir "' + $voices + '"' +
         ' > "' + $log + '" 2>&1'
$r = ([wmiclass]'Win32_Process').Create($inner)
Set-Content -LiteralPath (Join-Path $logs 'LATEST.txt') -Value $log -Encoding ascii

Write-Output ("wmi returverdi=" + $r.ReturnValue + " pid=" + $r.ProcessId)
Write-Output ("logg : " + $log + "   (LATEST.txt peker hit)")
Write-Output  "url  : http://127.0.0.1:1919  (health: /v2/health)"
Write-Output  "vent : ~10 s kaldt / ~3 s med varm cache; se etter linja 'zonos3: backend = Vulkan0'"
