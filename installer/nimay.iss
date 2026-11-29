; Nimay Server - Windows-installasjon (Inno Setup 6)
;
; Bygg:  installer\build-installer.ps1
; Krever Inno Setup 6 (ISCC.exe).
;
; Installasjonen gjor fire ting brukeren skal slippe a gjore selv:
;   1. sjekker maskinvaren og sier tydelig om PC-en er rask nok
;   2. installerer koden og lager Python-miljoet (forste gang, ca. 3 GB)
;   3. registrerer NimayServer som ekte Windows-tjeneste (NSSM)
;   4. apner port 8088, legger trayen i oppstarten og lager snarveier

#define AppName "Nimay"
#define AppVersion "0.5.0"
#define AppPublisher "Nimay"
#define ServiceName "NimayServer"

[Setup]
AppId={{9F2C4A31-7E8B-4D5C-9A10-3B6F8E2D7C41}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={autopf}\Nimay
DefaultGroupName=Nimay
DisableProgramGroupPage=yes
OutputDir=..\dist
OutputBaseFilename=Nimay-Setup-{#AppVersion}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayName=Nimay
SetupLogging=yes
UsePreviousTasks=yes

[Languages]
Name: "norwegian"; MessagesFile: "compiler:Languages\Norwegian.isl"

[Tasks]
Name: "service"; Description: "Registrer Nimay som Windows-tjeneste (starter automatisk ved oppstart)"; GroupDescription: "Oppsett:"; Flags: checkedonce
Name: "firewall"; Description: "Apne port 8088 for private nettverk, slik at telefonen finner PC-en"; GroupDescription: "Oppsett:"; Flags: checkedonce
Name: "tray"; Description: "Vis Nimay-ikonet i systemkurven nar du logger inn"; GroupDescription: "Oppsett:"; Flags: checkedonce
Name: "desktopicon"; Description: "Lag snarvei pa skrivebordet"; GroupDescription: "Oppsett:"; Flags: unchecked

[Files]
Source: "{#SourceDir}\app\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "{#SourceDir}\bin\nssm.exe"; DestDir: "{app}\bin"; Flags: ignoreversion
Source: "{#SourceDir}\hwcheck.ps1"; Flags: dontcopy

[Icons]
Name: "{group}\Nimay"; Filename: "powershell.exe"; Parameters: "-WindowStyle Hidden -ExecutionPolicy Bypass -File ""{app}\NimayTray.ps1"""; WorkingDir: "{app}"; Comment: "Status, paringskode og restart"
Name: "{group}\Avinstaller Nimay"; Filename: "{uninstallexe}"
Name: "{autodesktop}\Nimay"; Filename: "powershell.exe"; Parameters: "-WindowStyle Hidden -ExecutionPolicy Bypass -File ""{app}\NimayTray.ps1"""; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "powershell.exe"; Parameters: "-WindowStyle Hidden -ExecutionPolicy Bypass -File ""{app}\NimayTray.ps1"""; Description: "Apne Nimay-ikonet na"; Flags: postinstall nowait shellexec skipifsilent; Tasks: tray

[UninstallRun]
Filename: "{sys}\sc.exe"; Parameters: "stop {#ServiceName}"; Flags: runhidden waituntilterminated; RunOnceId: "stopservice"
Filename: "{app}\bin\nssm.exe"; Parameters: "remove {#ServiceName} confirm"; Flags: runhidden waituntilterminated; RunOnceId: "removeservice"
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall delete rule name=""Nimay Server (8088)"""; Flags: runhidden; RunOnceId: "rmfirewall"
Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\NimayTray.ps1"" -RemoveAutostart"; Flags: runhidden waituntilterminated; RunOnceId: "rmtray"; Tasks: tray

[UninstallDelete]
Type: filesandordirs; Name: "{app}\envs"
Type: filesandordirs; Name: "{app}\models"

[Code]
var
  HardwarePage: TInputOptionWizardPage;
  SetupPage: TOutputProgressWizardPage;
  HwJson: String;
  HwVerdict, HwHeadline, HwDetail, HwLine: String;
  TextModeOnly: Boolean;

function JsonValue(const Json, Key: String): String;
var
  P, Q: Integer;
begin
  Result := '';
  P := Pos('"' + Key + '":', Json);
  if P = 0 then Exit;
  P := P + Length(Key) + 3;
  while (P <= Length(Json)) and (Json[P] = ' ') do Inc(P);
  if (P <= Length(Json)) and (Json[P] = '"') then
  begin
    Inc(P);
    Q := Pos('"', Copy(Json, P, MaxInt));
    if Q > 0 then Result := Copy(Json, P, Q - 1);
  end
  else
  begin
    Q := P;
    while (Q <= Length(Json)) and (Json[Q] <> ',') and (Json[Q] <> '}') do Inc(Q);
    Result := Trim(Copy(Json, P, Q - P));
  end;
end;

procedure ReadHardware();
var
  Tmp, Cmd, Script: String;
  Code: Integer;
begin
  HwVerdict := 'medium';
  HwHeadline := 'Kunne ikke sjekke maskinvaren automatisk';
  HwDetail := 'Du kan fortsatt installere. Hvis PC-en er treg, velg tekstmodus.';
  HwLine := 'Maskinvare: ukjent';
  Script := ExpandConstant('{tmp}\hwcheck.ps1');
  Tmp := ExpandConstant('{tmp}\hw.json');
  DeleteFile(Tmp);
  if not FileExists(Script) then Exit;
  Cmd := '-NoProfile -ExecutionPolicy Bypass -File "' + Script + '" -Out "' + Tmp + '"';
  if not Exec('powershell.exe', Cmd, '', SW_HIDE, ewWaitUntilTerminated, Code) then Exit;
  if not FileExists(Tmp) then Exit;
  if LoadStringFromFile(Tmp, HwJson) then
  begin
    HwVerdict := JsonValue(HwJson, 'verdict');
    HwHeadline := JsonValue(HwJson, 'headline');
    HwDetail := JsonValue(HwJson, 'detail');
    HwLine := 'GPU: ' + JsonValue(HwJson, 'gpu') + ' (' + JsonValue(HwJson, 'vramMB') + ' MB VRAM)' +
              '  ·  RAM: ' + JsonValue(HwJson, 'ramGB') + ' GB' +
              '  ·  Ledig disk: ' + JsonValue(HwJson, 'diskFreeGB') + ' GB';
  end;
end;

function IconForVerdict(): String;
begin
  if HwVerdict = 'ok' then Result := '[ OK ]'
  else if HwVerdict = 'weak' then Result := '[ ! ]'
  else Result := '[ ~ ]';
end;

procedure InitializeWizard();
begin
  ExtractTemporaryFile('hwcheck.ps1');
  ReadHardware();

  HardwarePage := CreateInputOptionPage(wpWelcome,
    'Maskinvaren din',
    'Vi har sjekket om denne PC-en er rask nok',
    HwLine + #13#10#13#10 + IconForVerdict() + '  ' + HwHeadline + #13#10 + HwDetail,
    False, False);
  HardwarePage.Add('Installer i tekstmodus (uten tale) - anbefalt hvis PC-en er svak');
  HardwarePage.Values[0] := (HwVerdict = 'weak');

  SetupPage := CreateOutputProgressPage('Gjor klar Nimay',
    'Forste gang opprettes et Python-miljo og stemmemodellen lastes ned (ca. 13 GB).');
end;

function RunSetupScript(): Boolean;
var
  Cmd: String;
  Code: Integer;
  ProgressFile, Line: String;
  Step: Integer;
begin
  ProgressFile := ExpandConstant('{app}\setup-progress.txt');
  DeleteFile(ProgressFile);
  Cmd := '-NoProfile -ExecutionPolicy Bypass -File "' + ExpandConstant('{app}\nimay-setup.ps1') +
         '" -Root "' + ExpandConstant('{app}') + '" -TextMode ' + IntToStr(Ord(TextModeOnly));
  SetupPage.SetText('Oppretter Python-miljo …', 'Dette tar 10-20 minutter forste gang.');
  SetupPage.SetProgress(5, 100);
  SetupPage.Show;
  try
    if not Exec('powershell.exe', Cmd, '', SW_HIDE, ewWaitUntilTerminated, Code) then
    begin
      Result := False;
      Exit;
    end;
    Result := (Code = 0);
  finally
    SetupPage.Hide;
  end;
end;

procedure RegisterService();
var
  Nssm, App, Cmd: String;
  Code: Integer;
begin
  Nssm := ExpandConstant('{app}\bin\nssm.exe');
  App := ExpandConstant('{app}');
  if not FileExists(Nssm) then Exit;
  Exec(Nssm, 'install {#ServiceName} "' + App + '\start-server.cmd"', '', SW_HIDE, ewWaitUntilTerminated, Code);
  Exec(Nssm, 'set {#ServiceName} AppDirectory "' + App + '"', '', SW_HIDE, ewWaitUntilTerminated, Code);
  Exec(Nssm, 'set {#ServiceName} DisplayName "Nimay Server"', '', SW_HIDE, ewWaitUntilTerminated, Code);
  Exec(Nssm, 'set {#ServiceName} Description "Lokal norsk AI-assistent. Stemmetjener paa port 8088."', '', SW_HIDE, ewWaitUntilTerminated, Code);
  Exec(Nssm, 'set {#ServiceName} Start SERVICE_AUTO_START', '', SW_HIDE, ewWaitUntilTerminated, Code);
  Exec(Nssm, 'set {#ServiceName} AppStdout "' + App + '\server.out.log"', '', SW_HIDE, ewWaitUntilTerminated, Code);
  Exec(Nssm, 'set {#ServiceName} AppStderr "' + App + '\server.out.log"', '', SW_HIDE, ewWaitUntilTerminated, Code);
  Exec(Nssm, 'set {#ServiceName} AppRotateFiles 1', '', SW_HIDE, ewWaitUntilTerminated, Code);
  Exec(Nssm, 'set {#ServiceName} AppRotateBytes 10485760', '', SW_HIDE, ewWaitUntilTerminated, Code);
  Exec(Nssm, 'set {#ServiceName} AppExit Default Restart', '', SW_HIDE, ewWaitUntilTerminated, Code);
  Exec(Nssm, 'set {#ServiceName} AppRestartDelay 5000', '', SW_HIDE, ewWaitUntilTerminated, Code);
  Exec(ExpandConstant('{sys}\sc.exe'), 'start {#ServiceName}', '', SW_HIDE, ewWaitUntilTerminated, Code);
end;

procedure OpenFirewall();
var
  Code: Integer;
begin
  Exec(ExpandConstant('{sys}\netsh.exe'),
    'advfirewall firewall add rule name="Nimay Server (8088)" dir=in action=allow protocol=TCP localport=8088 profile=private,domain',
    '', SW_HIDE, ewWaitUntilTerminated, Code);
end;

procedure AddTrayAutostart();
var
  Code: Integer;
begin
  Exec('powershell.exe',
    '-NoProfile -ExecutionPolicy Bypass -File "' + ExpandConstant('{app}\NimayTray.ps1') + '" -SetAutostart',
    '', SW_HIDE, ewWaitUntilTerminated, Code);
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
  begin
    TextModeOnly := HardwarePage.Values[0];
    if not RunSetupScript() then
      MsgBox('Python-miljoet kunne ikke opprettes. Du kan kjore installasjonen pa nytt senere, ' +
             'eller starte Nimay-trayen og velge «Kjor oppsett pa nytt».', mbError, MB_OK);
    if WizardIsTaskSelected('service') then RegisterService();
    if WizardIsTaskSelected('firewall') then OpenFirewall();
    if WizardIsTaskSelected('tray') then AddTrayAutostart();
  end;
end;
