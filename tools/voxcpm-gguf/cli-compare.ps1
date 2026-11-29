$root = 'F:\nimay\voxcpm-gguf'
$env:PATH = "$root\build-vulkan\bin;" + $env:PATH
$exe = "$root\build-vulkan\bin\voxcpm2-cli.exe"
$base = "$root\models\VoxCPM2-BaseLM-Q8_0.gguf"
$ac = "$root\models\VoxCPM2-Acoustic-F16.gguf"
New-Item -ItemType Directory -Force "$root\out\cli" | Out-Null

$t10 = 'Jeg kjørte en benchmark med llama.cpp over Vulkan, og fikk omtrent atten tokens per sekund. Men KV-cachen spiste opp skjermkortminnet, så jeg måtte senke context length til fire tusen.'
$t02 = 'Haha, nei, det der hadde jeg virkelig ikke forventet! Du er helt umulig noen ganger.'

Write-Output "=== GPU total dedicated (all pids) before ==="
$all = Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUProcessMemory
[Math]::Round((($all | Measure-Object DedicatedUsage -Sum).Sum) / 1MB, 1)

Write-Output "=== 1) GPU, no10 (the slow sentence) ==="
$t = Get-Date
& $exe -t $t10 -o "$root\out\cli\no10-gpu.wav" --seed 42 $base $ac 2>&1 |
    Select-String -Pattern 'Elapsed|Audio:|ggml_vulkan: 0|Vulkan0|auto max_steps' | ForEach-Object { $_.Line }
Write-Output ("wall_s=" + [Math]::Round(((Get-Date) - $t).TotalSeconds, 2))

Write-Output "=== 2) GPU, no02 ==="
$t = Get-Date
& $exe -t $t02 -o "$root\out\cli\no02-gpu.wav" --seed 42 $base $ac 2>&1 |
    Select-String -Pattern 'Elapsed|Audio:|auto max_steps' | ForEach-Object { $_.Line }
Write-Output ("wall_s=" + [Math]::Round(((Get-Date) - $t).TotalSeconds, 2))

Write-Output "=== 3) CPU, no02 ==="
$t = Get-Date
& $exe -t $t02 -o "$root\out\cli\no02-cpu.wav" --seed 42 --cpu $base $ac 2>&1 |
    Select-String -Pattern 'Elapsed|Audio:|auto max_steps|ggml_vulkan' | ForEach-Object { $_.Line }
Write-Output ("wall_s=" + [Math]::Round(((Get-Date) - $t).TotalSeconds, 2))

Write-Output "=== GPU total dedicated (all pids) after ==="
$all = Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUProcessMemory
[Math]::Round((($all | Measure-Object DedicatedUsage -Sum).Sum) / 1MB, 1)
Write-Output "CLI-COMPARE-DONE"
