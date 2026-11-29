# Nimay Fase 0 - maskinvarekartlegging av Windows-vert (kjores via tools/rwin.py)
Write-Output '=== HOST ==='
hostname
[Environment]::OSVersion.VersionString
Write-Output '=== GPU ==='
Get-CimInstance Win32_VideoController | Select-Object Name, DriverVersion, DriverDate, VideoProcessor | Format-List
Write-Output '=== CPU ==='
Get-CimInstance Win32_Processor | Select-Object Name, NumberOfCores, NumberOfLogicalProcessors, MaxClockSpeed | Format-List
Write-Output '=== RAM ==='
'{0:N1} GB' -f ((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB)
Write-Output '=== TOOLS ==='
foreach ($t in @('python','py','pip','git','ollama','node','ffmpeg','docker','wsl','cmake','ninja')) {
  $c = Get-Command $t -ErrorAction SilentlyContinue
  if ($c) { '{0,-10} {1}' -f $t, $c.Source } else { '{0,-10} MISSING' -f $t }
}
Write-Output '=== PYTHON ==='
python --version 2>&1
Write-Output '=== DISK ==='
Get-PSDrive -PSProvider FileSystem | Select-Object Name, @{n='FreeGB'; e={[math]::Round($_.Free / 1GB, 1)}} | Format-Table -AutoSize
Write-Output '=== OLLAMA ==='
if (Get-Command ollama -ErrorAction SilentlyContinue) { ollama list 2>&1 }
Write-Output '=== LISTENING ==='
Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue | Where-Object { $_.LocalAddress -in @('0.0.0.0','::') } | Select-Object LocalPort, OwningProcess | Sort-Object LocalPort | Format-Table -AutoSize
