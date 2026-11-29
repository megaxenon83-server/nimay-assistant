# Setter opp bakgrunnsjobber som overlever SSH-okten (planlagte oppgaver).
$ErrorActionPreference = 'Continue'
$dir = 'F:\nimay\bench'
New-Item -ItemType Directory -Force -Path $dir | Out-Null

function Register-Job($name, $scriptPath, $asUser) {
    Unregister-ScheduledTask -TaskName $name -Confirm:$false -ErrorAction SilentlyContinue
    $action = New-ScheduledTaskAction -Execute 'powershell.exe' `
        -Argument ('-NoProfile -ExecutionPolicy Bypass -File "{0}"' -f $scriptPath) `
        -WorkingDirectory 'F:\nimay\app'
    if ($asUser) {
        $principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Highest
    } else {
        $principal = New-ScheduledTaskPrincipal -UserId 'SYSTEM' -LogonType ServiceAccount -RunLevel Highest
    }
    $settings = New-ScheduledTaskSettingsSet -ExecutionTimeLimit (New-TimeSpan -Hours 6) -StartWhenAvailable
    Register-ScheduledTask -TaskName $name -Action $action -Principal $principal -Settings $settings -Force | Out-Null
}

# nedlasting ma kjore som innlogget bruker, slik at den bruker samme modellmappe som ollama-tjeneren
Register-Job 'Nimay Pull Models' 'F:\nimay\tools\b580-pull2.ps1' $true
Register-Job 'Nimay Bench' 'F:\nimay\tools\b580-bench-task.ps1' $false

schtasks /Run /TN 'Nimay Pull Models' 2>&1 | Out-Null
Write-Output "nedlasting startet som $env:USERNAME"

$b = Get-ScheduledTask -TaskName 'Nimay Bench' -ErrorAction SilentlyContinue
Write-Output ("benk-oppgave: {0}" -f $b.State)
