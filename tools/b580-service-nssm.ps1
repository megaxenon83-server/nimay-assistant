# Siste forsok pa ekte tjeneste: NSSM. Faller tilbake til oppstartsoppgave hvis nedlasting feiler.
$ErrorActionPreference = 'Continue'
$sc = Join-Path $env:WINDIR 'System32\sc.exe'
$tool = 'F:\nimay\tools\nssm.exe'
$cmd = 'F:\nimay\start-server.cmd'

# rydd bort pywin32-tjenesten
& $sc stop NimayServer 2>&1 | Out-Null
& $sc delete NimayServer 2>&1 | Out-Null
Start-Sleep -Seconds 2

if (-not (Test-Path $tool)) {
    $zip = 'F:\nimay\tools\nssm.zip'
    New-Item -ItemType Directory -Force -Path 'F:\nimay\tools' | Out-Null
    $urls = @(
        'https://nssm.cc/release/nssm-2.24.zip',
        'https://github.com/kirillkovalenko/nssm/releases/download/2.24/nssm-2.24.zip'
    )
    $ok = $false
    foreach ($u in $urls) {
        try {
            Write-Output "laster $u"
            Invoke-WebRequest -Uri $u -OutFile $zip -TimeoutSec 120
            Expand-Archive -Path $zip -DestinationPath 'F:\nimay\tools\nssm' -Force
            $exe = Get-ChildItem 'F:\nimay\tools\nssm' -Recurse -Filter 'nssm.exe' |
                Where-Object { $_.FullName -match 'win64' } | Select-Object -First 1
            if (-not $exe) { $exe = Get-ChildItem 'F:\nimay\tools\nssm' -Recurse -Filter 'nssm.exe' | Select-Object -First 1 }
            Copy-Item $exe.FullName $tool -Force
            $ok = $true
            break
        } catch {
            Write-Output ("feilet: {0}" -f $_.Exception.Message)
        }
    }
    if (-not $ok) {
        Write-Output "NSSM kunne ikke lastes ned - bruker oppstartsoppgave i stedet"
        $action = New-ScheduledTaskAction -Execute 'cmd.exe' -Argument ('/c "{0}"' -f $cmd) -WorkingDirectory 'F:\nimay\app'
        $trigger = New-ScheduledTaskTrigger -AtStartup
        $settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit ([TimeSpan]::Zero) `
            -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1)
        Unregister-ScheduledTask -TaskName 'Nimay Server' -Confirm:$false -ErrorAction SilentlyContinue
        Register-ScheduledTask -TaskName 'Nimay Server' -Action $action -Trigger $trigger -Settings $settings `
            -User 'SYSTEM' -RunLevel Highest -Force | Out-Null
        schtasks /Run /TN 'Nimay Server' 2>&1 | Out-Null
        Write-Output "oppstartsoppgave opprettet (kjorer som SYSTEM ved oppstart)"
        exit 0
    }
}

Write-Output "=== installerer med NSSM ==="
& $tool install NimayServer $cmd 2>&1 | Out-Null
& $tool set NimayServer AppDirectory 'F:\nimay\app' 2>&1 | Out-Null
& $tool set NimayServer DisplayName 'Nimay Server' 2>&1 | Out-Null
& $tool set NimayServer Description 'Lokal norsk AI-assistent. Stemmetjener paa port 8088.' 2>&1 | Out-Null
& $tool set NimayServer Start SERVICE_AUTO_START 2>&1 | Out-Null
& $tool set NimayServer AppStdout 'F:\nimay\app\server.out.log' 2>&1 | Out-Null
& $tool set NimayServer AppStderr 'F:\nimay\app\server.out.log' 2>&1 | Out-Null
& $tool set NimayServer AppRotateFiles 1 2>&1 | Out-Null
& $tool set NimayServer AppRotateBytes 10485760 2>&1 | Out-Null
& $tool set NimayServer AppExit Default Restart 2>&1 | Out-Null
& $tool set NimayServer AppRestartDelay 5000 2>&1 | Out-Null

Write-Output "=== starter ==="
& $sc start NimayServer 2>&1 | Select-Object -First 3
Start-Sleep -Seconds 5
& $sc query NimayServer 2>&1 | Select-String -Pattern 'STATE' | ForEach-Object { $_.Line.Trim() }
