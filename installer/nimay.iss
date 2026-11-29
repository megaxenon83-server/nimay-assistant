; Nimay Server - Inno Setup-skript
;
; Bygg:  installer\build-installer.ps1
; Krever Inno Setup 6 (winget install JRSoftware.InnoSetup)
;
; Installatoren er liten med vilje: den inneholder koden, ikke modellene.
; Forste kjoring av "Sett opp Nimay" laster ned PyTorch og VoxCPM2 (~13 GB)
; og viser framdrift. Det er samme modell som pa utviklermaskinen.

#define AppName "Nimay Server"
#define AppVersion "0.5.0"
#define AppPublisher "Nimay"
#define AppURL "https://github.com/"

[Setup]
AppId={{8E4C1B2A-6F3D-4A7E-9C21-5B7A9D2E4F10}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL={#AppURL}
DefaultDirName={autopf}\Nimay
DefaultGroupName=Nimay
DisableProgramGroupPage=yes
OutputDir=..\dist
OutputBaseFilename=Nimay-Server-{#AppVersion}-setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayIcon={app}\NimayServer.cmd
; Installatoren er usignert. Windows SmartScreen vil advare til den er signert
; med et kode-signeringssertifikat.

[Languages]
Name: "norwegian"; MessagesFile: "compiler:Languages\Norwegian.isl"

[Tasks]
Name: "firewall"; Description: "Apne port 8088 i Windows-brannmuren (kreves for at telefonen skal finne tjeneren pa nettverket)"; GroupDescription: "Nettverk:"
Name: "startup"; Description: "Start Nimay automatisk nar du logger inn"; GroupDescription: "Oppstart:"; Flags: unchecked

[Files]
Source: "{#SourceDir}\nimay\*"; DestDir: "{app}\nimay"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "{#SourceDir}\installer\NimayServer.cmd"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#SourceDir}\installer\setup-nimay.ps1"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#SourceDir}\README.md"; DestDir: "{app}"; Flags: ignoreversion skipifsourcedoesntexist
Source: "{#SourceDir}\docs\design\DESIGN.md"; DestDir: "{app}\docs\design"; Flags: ignoreversion skipifsourcedoesntexist
Source: "{#SourceDir}\voices\profiles.json"; DestDir: "{app}\voices"; Flags: onlyifdoesntexist skipifsourcedoesntexist

[Icons]
Name: "{group}\Nimay Server"; Filename: "{app}\NimayServer.cmd"; WorkingDir: "{app}"
Name: "{group}\Sett opp Nimay"; Filename: "powershell.exe"; Parameters: "-ExecutionPolicy Bypass -NoProfile -File ""{app}\setup-nimay.ps1"""; WorkingDir: "{app}"
Name: "{group}\Avinstaller Nimay"; Filename: "{uninstallexe}"
Name: "{autodesktop}\Nimay Server"; Filename: "{app}\NimayServer.cmd"; WorkingDir: "{app}"; Tasks: startup

[Run]
Filename: "powershell.exe"; Parameters: "-ExecutionPolicy Bypass -NoProfile -File ""{app}\setup-nimay.ps1"""; Description: "Sett opp Nimay na (laster ned ca. 13 GB)"; Flags: postinstall shellexec waituntilterminated
Filename: "{app}\NimayServer.cmd"; Description: "Start Nimay Server"; Flags: postinstall nowait shellexec skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}\envs"
Type: filesandordirs; Name: "{app}\models"
Type: filesandordirs; Name: "{app}\voices"

[Code]
procedure CurStepChanged(CurStep: TSetupStep);
var
  ResultCode: Integer;
begin
  if (CurStep = ssPostInstall) and WizardIsTaskSelected('firewall') then
  begin
    Exec('netsh', 'advfirewall firewall add rule name="Nimay Server (8088)" dir=in action=allow protocol=TCP localport=8088 profile=private', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  ResultCode: Integer;
begin
  if CurUninstallStep = usPostUninstall then
    Exec('netsh', 'advfirewall firewall delete rule name="Nimay Server (8088)"', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
end;
