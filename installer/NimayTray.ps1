# Nimay Tray - status, paringskode og tjenestekontroll i systemkurven.
#
# Kjor:  powershell -WindowStyle Hidden -ExecutionPolicy Bypass -File NimayTray.ps1
#
# Forste gang: hoyreklikk -> "Logg inn med PIN". PIN-en byttes mot et token som
# lagres kryptert med DPAPI (bare denne brukeren kan lese det). Deretter kan du
# lage nye paringskoder uten a taste PIN, sa lenge tokenet er gyldig.
#
# Trayen styrer tjenesten NimayServer via en forhandslagret oppgave
# ("Nimay Restart"), slik at du slipper UAC hver gang.

param(
    [string]$Base = "http://127.0.0.1:8088",
    [switch]$SelfTest,
    [switch]$InstallHelper,
    [switch]$RemoveHelper,
    [switch]$SetAutostart,
    [string]$Pin = ""
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

$script:CfgDir = Join-Path $env:LOCALAPPDATA 'Nimay'
$script:CfgFile = Join-Path $script:CfgDir 'tray.json'
$script:Base = $Base.TrimEnd('/')
$script:LogFile = Join-Path $script:CfgDir 'tray.log'
$script:HelperTask = 'Nimay Restart'
$script:ServiceName = 'NimayServer'

New-Item -ItemType Directory -Force -Path $script:CfgDir | Out-Null

# ---------------------------------------------------------------- hjelpere

function Write-TrayLog([string]$msg) {
    $line = "[{0}] {1}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $msg
    try { Add-Content -Path $script:LogFile -Value $line -Encoding UTF8 } catch { }
}

function Protect-Text([string]$text) {
    $sec = ConvertTo-SecureString $text -AsPlainText -Force
    return ConvertFrom-SecureString $sec
}

function Unprotect-Text([string]$protected) {
    $sec = ConvertTo-SecureString $protected
    $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)
    try { return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr) }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr) }
}

function Load-Config {
    if (Test-Path $script:CfgFile) {
        try { return Get-Content $script:CfgFile -Raw | ConvertFrom-Json } catch { }
    }
    return [pscustomobject]@{
        baseUrl        = $script:Base
        token          = $null
        lastCode       = $null
        lastExpires    = 0
        lastQr         = $null
        autostart      = $false
    }
}

function Save-Config($cfg) {
    $cfg | ConvertTo-Json | Set-Content -Path $script:CfgFile -Encoding UTF8
}

function Get-Token() {
    $cfg = Load-Config
    if ($cfg.token) {
        try { return Unprotect-Text $cfg.token } catch { return $null }
    }
    return $null
}

function Save-Token([string]$token) {
    $cfg = Load-Config
    $cfg.token = Protect-Text $token
    $cfg.baseUrl = $script:Base
    Save-Config $cfg
}

function Invoke-Api {
    param([string]$Method, [string]$Path, $Body, [switch]$Auth)
    $headers = @{}
    if ($Auth) {
        $t = Get-Token
        if (-not $t) { throw "Ikke innlogget. Hoyreklikk -> Logg inn med PIN." }
        $headers['Authorization'] = "Bearer $t"
    }
    $p = @{ Uri = "$script:Base$Path"; Method = $Method; TimeoutSec = 90; Headers = $headers; UseBasicParsing = $true }
    if ($Body) {
        $p.Body = ($Body | ConvertTo-Json -Compress)
        $p.ContentType = 'application/json'
    }
    Invoke-RestMethod @p
}

function Get-Health {
    try { return Invoke-Api -Method GET -Path '/api/health' } catch { return $null }
}

function Service-Status {
    $s = Get-Service -Name $script:ServiceName -ErrorAction SilentlyContinue
    if ($s) { return $s.Status } else { return 'Mangler' }
}

# ---------------------------------------------------------------- tjenestestyring

function Invoke-Helper($action) {
    $task = Get-ScheduledTask -TaskName $script:HelperTask -ErrorAction SilentlyContinue
    if ($task) {
        schtasks /Run /TN $script:HelperTask 2>&1 | Out-Null
        return $true
    }
    # uten hjelpeoppgave: prov direkte (virker bare om trayen er forhoyet)
    try {
        if ($action -eq 'restart') {
            & sc.exe stop $script:ServiceName | Out-Null
            Start-Sleep -Seconds 3
            & sc.exe start $script:ServiceName | Out-Null
        } elseif ($action -eq 'stop') {
            & sc.exe stop $script:ServiceName | Out-Null
        } else {
            & sc.exe start $script:ServiceName | Out-Null
        }
        return $true
    } catch {
        return $false
    }
}

function Install-HelperTask {
    $cmd = "cmd /c sc stop $($script:ServiceName) & timeout /t 3 /nobreak >nul & sc start $($script:ServiceName)"
    $action = New-ScheduledTaskAction -Execute 'cmd.exe' -Argument "/c $cmd"
    $principal = New-ScheduledTaskPrincipal -UserId 'SYSTEM' -LogonType ServiceAccount -RunLevel Highest
    Register-ScheduledTask -TaskName $script:HelperTask -Action $action -Principal $principal -Force | Out-Null
    Write-Host "Hjelpeoppgave '$($script:HelperTask)' opprettet (restart uten UAC)."
}

function Remove-HelperTask {
    Unregister-ScheduledTask -TaskName $script:HelperTask -Confirm:$false -ErrorAction SilentlyContinue
    Write-Host "Hjelpeoppgave fjernet."
}

# ---------------------------------------------------------------- autostart

function Set-Autostart([bool]$on) {
    $startup = [Environment]::GetFolderPath('Startup')
    $lnk = Join-Path $startup 'Nimay Tray.lnk'
    if ($on) {
        $self = Join-Path $PSScriptRoot 'NimayTray.ps1'
        if (-not (Test-Path $self)) { $self = $PSCommandPath }
        $sh = New-Object -ComObject WScript.Shell
        $s = $sh.CreateShortcut($lnk)
        $s.TargetPath = 'powershell.exe'
        $s.Arguments = "-WindowStyle Hidden -ExecutionPolicy Bypass -File `"$self`""
        $s.WorkingDirectory = Split-Path $self
        $s.IconLocation = 'powershell.exe,0'
        $s.Save()
        Write-Host "Lagt i oppstart: $lnk"
    } else {
        if (Test-Path $lnk) { Remove-Item $lnk -Force }
        Write-Host "Fjernet fra oppstart."
    }
}

# ---------------------------------------------------------------- paringsvindu

function Show-PairWindow($code, [int]$secondsLeft, [string]$qrPath) {
    $form = New-Object System.Windows.Forms.Form
    $form.Text = 'Nimay – paringskode'
    $form.Size = New-Object System.Drawing.Size(420, 560)
    $form.StartPosition = 'CenterScreen'
    $form.TopMost = $true
    $form.FormBorderStyle = 'FixedDialog'
    $form.MaximizeBox = $false
    $form.MinimizeBox = $false
    $form.BackColor = [System.Drawing.Color]::FromArgb(20, 18, 15)

    $title = New-Object System.Windows.Forms.Label
    $title.Text = 'Skann denne i Nimay-appen'
    $title.ForeColor = [System.Drawing.Color]::FromArgb(236, 236, 241)
    $title.Font = New-Object System.Drawing.Font('Segoe UI', 13, [System.Drawing.FontStyle]::Bold)
    $title.AutoSize = $true
    $title.Location = New-Object System.Drawing.Point(28, 18)
    $form.Controls.Add($title)

    if ($qrPath -and (Test-Path $qrPath)) {
        $img = [System.Drawing.Image]::FromFile($qrPath)
        $box = New-Object System.Windows.Forms.PictureBox
        $box.Image = $img
        $box.SizeMode = 'Zoom'
        $box.Size = New-Object System.Drawing.Size(340, 340)
        $box.Location = New-Object System.Drawing.Point(32, 52)
        $form.Controls.Add($box)
    }

    $codeLabel = New-Object System.Windows.Forms.Label
    $codeLabel.Text = $code
    $codeLabel.ForeColor = [System.Drawing.Color]::FromArgb(217, 165, 102)
    $codeLabel.Font = New-Object System.Drawing.Font('Consolas', 22, [System.Drawing.FontStyle]::Bold)
    $codeLabel.AutoSize = $true
    $codeLabel.Location = New-Object System.Drawing.Point(32, 402)
    $form.Controls.Add($codeLabel)

    $hint = New-Object System.Windows.Forms.Label
    $hint.ForeColor = [System.Drawing.Color]::FromArgb(160, 160, 171)
    $hint.Font = New-Object System.Drawing.Font('Segoe UI', 9)
    $hint.AutoSize = $true
    $hint.Location = New-Object System.Drawing.Point(32, 444)
    $hint.Text = 'Gyldig i 5 minutter · kan brukes én gang'
    $form.Controls.Add($hint)

    $left = $secondsLeft
    $count = New-Object System.Windows.Forms.Label
    $count.ForeColor = [System.Drawing.Color]::FromArgb(160, 160, 171)
    $count.Font = New-Object System.Drawing.Font('Segoe UI', 9)
    $count.AutoSize = $true
    $count.Location = New-Object System.Drawing.Point(32, 466)
    $count.Text = "Utløper om $left s"
    $form.Controls.Add($count)

    $copy = New-Object System.Windows.Forms.Button
    $copy.Text = 'Kopier kode'
    $copy.Size = New-Object System.Drawing.Size(140, 34)
    $copy.Location = New-Object System.Drawing.Point(32, 492)
    $copy.Add_Click({ [System.Windows.Forms.Clipboard]::SetText($code) })
    $form.Controls.Add($copy)

    $new = New-Object System.Windows.Forms.Button
    $new.Text = 'Lag ny kode'
    $new.Size = New-Object System.Drawing.Size(140, 34)
    $new.Location = New-Object System.Drawing.Point(182, 492)
    $new.Add_Click({
        $form.Close()
        try { New-Pairing $true } catch { Show-Balloon 'Kunne ikke lage ny kode' $_.Exception.Message 'Warning' }
    })
    $form.Controls.Add($new)

    $timer = New-Object System.Windows.Forms.Timer
    $timer.Interval = 1000
    $timer.Add_Tick({
        $left--
        if ($left -le 0) {
            $count.Text = 'Utløpt – lag en ny kode'
            $count.ForeColor = [System.Drawing.Color]::FromArgb(217, 136, 123)
            $timer.Stop()
        } else {
            $count.Text = "Utløper om $left s"
        }
    })
    $timer.Start()
    $form.Add_FormClosed({ $timer.Stop(); $timer.Dispose() })
    [void]$form.ShowDialog()
}

function New-Pairing([bool]$force = $false) {
    $cfg = Load-Config
    $now = [int][double]::Parse((Get-Date -UFormat %s))
    if (-not $force -and $cfg.lastCode -and $cfg.lastQr -and (Test-Path $cfg.lastQr) -and $cfg.lastExpires -gt ($now + 10)) {
        # husk forrige kode sa lenge den er gyldig
        Show-PairWindow -code $cfg.lastCode -secondsLeft ($cfg.lastExpires - $now) -qrPath $cfg.lastQr
        return
    }

    if (-not (Get-Token)) {
        $balloon = Show-Balloon 'Nimay' 'Logg inn med PIN først (høyreklikk på ikonet).' 'Info'
        return
    }

    $p = Invoke-Api -Method POST -Path '/api/pair/start' -Body @{} -Auth
    $qr = Join-Path $script:CfgDir "pair-$($p.kode).png"
    [IO.File]::WriteAllBytes($qr, [Convert]::FromBase64String($p.qr_png_base64))
    $cfg.lastCode = $p.kode
    $cfg.lastQr = $qr
    $cfg.lastExpires = $now + [int]$p.utloper_s
    Save-Config $cfg
    Write-TrayLog "ny paringskode $($p.kode)"
    Show-PairWindow -code $p.kode -secondsLeft ([int]$p.utloper_s) -qrPath $qr
}

# ---------------------------------------------------------------- login

function Show-LoginDialog {
    $form = New-Object System.Windows.Forms.Form
    $form.Text = 'Logg inn på Nimay'
    $form.Size = New-Object System.Drawing.Size(360, 240)
    $form.StartPosition = 'CenterScreen'
    $form.FormBorderStyle = 'FixedDialog'
    $form.MaximizeBox = $false
    $form.MinimizeBox = $false
    $form.BackColor = [System.Drawing.Color]::FromArgb(20, 18, 15)

    $lbl = New-Object System.Windows.Forms.Label
    $lbl.Text = 'Eier-PIN (tastes bare én gang):'
    $lbl.ForeColor = [System.Drawing.Color]::FromArgb(236, 236, 241)
    $lbl.AutoSize = $true
    $lbl.Location = New-Object System.Drawing.Point(20, 18)
    $form.Controls.Add($lbl)

    $pinBox = New-Object System.Windows.Forms.TextBox
    $pinBox.UseSystemPasswordChar = $true
    $pinBox.Location = New-Object System.Drawing.Point(20, 46)
    $pinBox.Width = 300
    $form.Controls.Add($pinBox)

    $ok = New-Object System.Windows.Forms.Button
    $ok.Text = 'Logg inn'
    $ok.Location = New-Object System.Drawing.Point(200, 90)
    $ok.Size = New-Object System.Drawing.Size(120, 32)
    $ok.Add_Click({
        try {
            $r = Invoke-Api -Method POST -Path '/api/login' -Body @{ navn = 'eier'; pin = $pinBox.Text }
            Save-Token $r.token
            Save-BaseUrl
            $form.Tag = 'ok'
            $form.Close()
        } catch {
            [System.Windows.Forms.MessageBox]::Show("Innlogging feilet: $($_.Exception.Message)", 'Nimay')
        }
    })
    $form.Controls.Add($ok)

    $cancel = New-Object System.Windows.Forms.Button
    $cancel.Text = 'Avbryt'
    $cancel.Location = New-Object System.Drawing.Point(80, 90)
    $cancel.Size = New-Object System.Drawing.Size(100, 32)
    $cancel.Add_Click({ $form.Close() })
    $form.Controls.Add($cancel)

    $form.ShowDialog() | Out-Null
    return ($form.Tag -eq 'ok')
}

function Save-BaseUrl {
    $cfg = Load-Config
    $cfg.baseUrl = $script:Base
    Save-Config $cfg
}

# ---------------------------------------------------------------- ballong

function Show-Balloon([string]$title, [string]$text, [string]$icon = 'Info') {
    if (-not $script:Notify) { return }
    $script:Notify.BalloonTipTitle = $title
    $script:Notify.BalloonTipText = $text
    $script:Notify.BalloonTipIcon = $icon
    $script:Notify.ShowBalloonTip(4000)
}

# ---------------------------------------------------------------- ikon

function New-DotIcon([System.Drawing.Color]$color) {
    $bmp = New-Object System.Drawing.Bitmap 32, 32
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = 'AntiAlias'
    $g.Clear([System.Drawing.Color]::Transparent)
    $brush = New-Object System.Drawing.SolidBrush $color
    $g.FillEllipse($brush, 4, 4, 24, 24)
    $brush.Dispose()
    $g.Dispose()
    return [System.Drawing.Icon]::FromHandle($bmp.GetHicon())
}

# ---------------------------------------------------------------- selftest

if ($SelfTest) {
    Write-Host "Nimay Tray selftest mot $script:Base"
    $h = Get-Health
    if (-not $h) { Write-Host "FEIL: ingen svar fra $script:Base"; exit 1 }
    Write-Host ("helse: modell={0} oppstart={1}s" -f $h.modell_lastet, $h.oppstart_s)

    $token = Get-Token
    if (-not $token -and $Pin) {
        $r = Invoke-Api -Method POST -Path '/api/login' -Body @{ navn = 'eier'; pin = $Pin }
        Save-Token $r.token
        Write-Host "logget inn og lagret token (kryptert)"
        $token = $r.token
    }
    if (-not $token) { Write-Host "FEIL: ingen token og ingen -Pin gitt"; exit 1 }

    $p = Invoke-Api -Method POST -Path '/api/pair/start' -Body @{} -Auth
    $qr = Join-Path $script:CfgDir 'selftest-qr.png'
    [IO.File]::WriteAllBytes($qr, [Convert]::FromBase64String($p.qr_png_base64))
    Write-Host ("paringskode: {0} (gyldig {1} s)" -f $p.kode, $p.utloper_s)
    Write-Host ("QR: {0} ({1} bytes)" -f $qr, (Get-Item $qr).Length)
    Write-Host ("tjeneste: {0}" -f (Service-Status))
    exit 0
}

if ($InstallHelper) { Install-HelperTask; exit 0 }
if ($RemoveHelper) { Remove-HelperTask; exit 0 }
if ($SetAutostart) { Set-Autostart $true; exit 0 }

# ---------------------------------------------------------------- hovedprogram

$mutex = New-Object System.Threading.Mutex($false, 'Global\NimayTray')
if (-not $mutex.WaitOne(0)) {
    Write-TrayLog "trayen kjorer allerede"
    exit 0
}

$script:Notify = New-Object System.Windows.Forms.NotifyIcon
$script:Notify.Icon = New-DotIcon ([System.Drawing.Color]::Gray)
$script:Notify.Text = 'Nimay – sjekker …'
$script:Notify.Visible = $true
$script:lastState = ''

$menu = New-Object System.Windows.Forms.ContextMenuStrip

$header = New-Object System.Windows.Forms.ToolStripMenuItem
$header.Text = 'Nimay · sjekker …'
$header.Enabled = $false
[void]$menu.Items.Add($header)
[void]$menu.Items.Add((New-Object System.Windows.Forms.ToolStripSeparator))

$miPair = New-Object System.Windows.Forms.ToolStripMenuItem
$miPair.Text = 'Vis paringskode'
$miPair.Add_Click({
    try { New-Pairing $false } catch { Show-Balloon 'Nimay' $_.Exception.Message 'Error' }
})
[void]$menu.Items.Add($miPair)

$miLogin = New-Object System.Windows.Forms.ToolStripMenuItem
$miLogin.Text = 'Logg inn med PIN …'
$miLogin.Add_Click({
    if (Show-LoginDialog) { Show-Balloon 'Nimay' 'Innlogget. Nå kan du lage paringskoder.' 'Info' }
})
[void]$menu.Items.Add($miLogin)

$miCopy = New-Object System.Windows.Forms.ToolStripMenuItem
$miCopy.Text = 'Kopier tjeneradresse'
$miCopy.Add_Click({ [System.Windows.Forms.Clipboard]::SetText($script:Base) })
[void]$menu.Items.Add($miCopy)

$miOpen = New-Object System.Windows.Forms.ToolStripMenuItem
$miOpen.Text = 'Åpne Voice Studio'
$miOpen.Add_Click({ Start-Process "$script:Base/" })
[void]$menu.Items.Add($miOpen)

[void]$menu.Items.Add((New-Object System.Windows.Forms.ToolStripSeparator))

$miRestart = New-Object System.Windows.Forms.ToolStripMenuItem
$miRestart.Text = 'Restart tjenesten'
$miRestart.Add_Click({
    if (Invoke-Helper 'restart') { Show-Balloon 'Nimay' 'Tjenesten starter på nytt (ca. 90 s).' 'Info' }
    else { Show-Balloon 'Nimay' 'Krever administrator. Kjør: Installer-Nimay.ps1 -InstallHelper' 'Warning' }
})
[void]$menu.Items.Add($miRestart)

$miToggle = New-Object System.Windows.Forms.ToolStripMenuItem
$miToggle.Text = 'Stopp tjenesten'
$miToggle.Add_Click({
    $status = Service-Status
    if ($status -eq 'Running') {
        if (Invoke-Helper 'stop') { Show-Balloon 'Nimay' 'Tjenesten er stoppet.' 'Info' }
    } else {
        if (Invoke-Helper 'start') { Show-Balloon 'Nimay' 'Tjenesten starter …' 'Info' }
    }
})
[void]$menu.Items.Add($miToggle)

$miLog = New-Object System.Windows.Forms.ToolStripMenuItem
$miLog.Text = 'Åpne loggen'
$miLog.Add_Click({
    foreach ($p in @('F:\nimay\app\server.out.log', 'F:\nimay\app\service.log')) {
        if (Test-Path $p) { Start-Process notepad.exe $p; return }
    }
    Show-Balloon 'Nimay' 'Fant ingen loggfil.' 'Warning'
})
[void]$menu.Items.Add($miLog)

[void]$menu.Items.Add((New-Object System.Windows.Forms.ToolStripSeparator))

$miAuto = New-Object System.Windows.Forms.ToolStripMenuItem
$miAuto.Text = 'Start trayen ved innlogging'
$miAuto.CheckOnClick = $true
$miAuto.Add_Click({
    Set-Autostart $miAuto.Checked
    $cfg = Load-Config; $cfg.autostart = $miAuto.Checked; Save-Config $cfg
})
[void]$menu.Items.Add($miAuto)

$miQuit = New-Object System.Windows.Forms.ToolStripMenuItem
$miQuit.Text = 'Avslutt trayen (tjenesten fortsetter)'
$miQuit.Add_Click({
    $script:Notify.Visible = $false
    [System.Windows.Forms.Application]::Exit()
})
[void]$menu.Items.Add($miQuit)

$script:Notify.ContextMenuStrip = $menu

function Update-Status {
    $h = Get-Health
    $svc = Service-Status
    if ($h -and $h.modell_lastet) {
        $state = 'ok'
        $script:Notify.Icon = New-DotIcon ([System.Drawing.Color]::FromArgb(143, 176, 170))
        $text = "Nimay · kjører (modell lastet)"
    } elseif ($h) {
        $state = 'loading'
        $script:Notify.Icon = New-DotIcon ([System.Drawing.Color]::FromArgb(217, 165, 102))
        $text = "Nimay · laster modell"
    } else {
        $state = 'down'
        $script:Notify.Icon = New-DotIcon ([System.Drawing.Color]::FromArgb(120, 120, 130))
        $text = "Nimay · ikke tilgjengelig"
    }
    $script:Notify.Text = $text.Substring(0, [Math]::Min(63, $text.Length))
    $header.Text = "$text  ·  tjeneste: $svc"
    $miToggle.Text = if ($svc -eq 'Running') { 'Stopp tjenesten' } else { 'Start tjenesten' }
    $miLogin.Enabled = -not (Get-Token)
    if ($state -ne $script:lastState) {
        Write-TrayLog "status: $state (tjeneste $svc)"
        $script:lastState = $state
    }
}

$timer = New-Object System.Windows.Forms.Timer
$timer.Interval = 15000
$timer.Add_Tick({ try { Update-Status } catch { } })
$timer.Start()

Update-Status
$cfg0 = Load-Config
$miAuto.Checked = [bool]$cfg0.autostart
Write-TrayLog "tray startet mot $script:Base"

$context = New-Object System.Windows.Forms.ApplicationContext
[System.Windows.Forms.Application]::Run($context)
$timer.Stop()
$script:Notify.Dispose()
$mutex.ReleaseMutex()
