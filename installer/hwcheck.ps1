# Maskinvaresjekk for Nimay-installasjonen.
# Skriver JSON som installatoren leser og viser som en dom i klartekst.
param([Parameter(Mandatory = $true)][string]$Out)

$ErrorActionPreference = 'SilentlyContinue'

function Get-VramMB($name) {
    # Finner dedikert VRAM fra registeret (WMI rapporterer ofte feil for >4 GB)
    $keys = Get-ChildItem 'HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}' -ErrorAction SilentlyContinue
    foreach ($k in $keys) {
        $p = Get-ItemProperty $k.PSPath -ErrorAction SilentlyContinue
        if ($p.DriverDesc -and $name -and ($p.DriverDesc -like "*$($name.Split(' ')[0])*")) {
            if ($p.'HardwareInformation.qwMemorySize') {
                return [math]::Round([int64]$p.'HardwareInformation.qwMemorySize' / 1MB, 0)
            }
        }
    }
    return 0
}

$gpu = Get-CimInstance Win32_VideoController |
    Where-Object { $_.Name -notmatch 'Basic Display|Remote|Virtual' } |
    Sort-Object -Property @{ Expression = { if ($_.Name -match 'Arc|GeForce|Radeon|RTX|GTX') { 0 } else { 1 } } } |
    Select-Object -First 1

$ramGB = [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB, 1)
$disk = Get-PSDrive -Name ($env:SystemDrive.TrimEnd(':')) -ErrorAction SilentlyContinue
$freeGB = if ($disk) { [math]::Round($disk.Free / 1GB, 1) } else { 0 }

$gpuName = if ($gpu) { $gpu.Name } else { 'Ukjent' }
$vram = if ($gpu) { Get-VramMB $gpu.Name } else { 0 }
$integrated = $gpuName -match 'Intel\(R\) UHD|Intel\(R\) HD|Radeon\(TM\) Graphics|Vega'

$verdict = 'ok'
$headline = 'Denne PC-en er klar for lokal assistent'
$detail = 'Du har en dedikert GPU med nok minne til at stemmen kan kjore lokalt.'

if ($integrated -or $vram -lt 4000) {
    $verdict = 'weak'
    $headline = 'Denne PC-en er ikke rask nok for talemodellen'
    $detail = 'Uten en dedikert GPU blir stemmen svart treg. Du kan installere Nimay i tekstmodus, eller avbryte og bruke en annen PC.'
} elseif ($vram -lt 8000) {
    $verdict = 'medium'
    $headline = 'Denne PC-en kan kjore Nimay, men tregere enn anbefalt'
    $detail = 'Stemmemodellen trenger ca. 6,5 GB skjermminne. Med denne GPU-en vil svarene ta lengre tid.'
}
if ($ramGB -lt 16) {
    if ($verdict -eq 'ok') { $verdict = 'medium'; $headline = 'Denne PC-en kan kjore Nimay, men har lite minne'; $detail = '16 GB RAM eller mer anbefales.' }
}
if ($freeGB -lt 25) {
    $verdict = 'weak'
    $headline = 'For lite ledig diskplass'
    $detail = "Nimay trenger ca. 25 GB ledig. Denne maskinen har $freeGB GB."
}

$data = [pscustomobject]@{
    gpu        = $gpuName
    vramMB     = $vram
    ramGB      = $ramGB
    diskFreeGB = $freeGB
    verdict    = $verdict
    headline   = $headline
    detail     = $detail
}

$data | ConvertTo-Json -Compress | Set-Content -Path $Out -Encoding UTF8
