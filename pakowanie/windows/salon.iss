[Setup]
AppId=SalonFryzjerski.maksiu0284
AppName=Salon Fryzjerski
AppPublisher=Maksymilian Staszewski
AppVersion={#MyVersion}
VersionInfoVersion={#MyVersion}.0
VersionInfoDescription=Instalator Salon Fryzjerski
VersionInfoCompany=Maksymilian Staszewski
VersionInfoProductName=Salon Fryzjerski
DisableWelcomePage=no
DefaultDirName={localappdata}\Programs\SalonFryzjerski
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
DisableProgramGroupPage=yes
DisableDirPage=yes
OutputDir=..\..\pakiety
OutputBaseFilename=SalonFryzjerski-{#MyVersion}-Windows-x64-Setup
SetupIconFile=..\..\build\salon.ico
UninstallDisplayIcon={app}\Salon.exe
WizardStyle=modern
Compression=lzma2/normal
SolidCompression=yes
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "polish"; MessagesFile: "compiler:Languages\Polish.isl"
[Tasks]
Name: "desktopicon"; Description: "Utwórz skrót na pulpicie"
Name: "startup"; Description: "Uruchamiaj po zalogowaniu do systemu"; Flags: unchecked
[Files]
Source: "..\..\dist\Salon\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "..\..\LICENSE.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\instrukcje\Instalacja.md"; DestDir: "{app}"; Flags: ignoreversion
[Icons]
Name: "{userprograms}\Odinstaluj Salon Fryzjerski"; Filename: "{uninstallexe}"
Name: "{userprograms}\Salon Fryzjerski"; Filename: "{app}\Salon.exe"
Name: "{userdesktop}\Salon Fryzjerski"; Filename: "{app}\Salon.exe"; Tasks: desktopicon
[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "SalonFryzjerski"; ValueData: """{app}\Salon.exe"""; Tasks: startup; Flags: uninsdeletevalue
[INI]
Filename: "{app}\instalacja.txt"; Section: "Salon"; Key: "Id"; String: "{code:NumerInstalacji}"
[UninstallDelete]
Type: files; Name: "{app}\instalacja.txt"
[Code]
function NumerInstalacji(Param: String): String;
begin
  Result := GetDateTimeString('yyyymmddhhnnss', '-', ':') + '-' + IntToStr(Random(100000000));
end;
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Cmd: String;
begin
  if (CurUninstallStep = usUninstall) and RegQueryStringValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'SalonFryzjerski', Cmd) then
    if Pos(ExpandConstant('{app}\Salon.exe'), Cmd) > 0 then
      RegDeleteValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'SalonFryzjerski');
end;
[Run]
Filename: "{app}\Salon.exe"; Description: "Otwórz Salon Fryzjerski"; Flags: postinstall nowait skipifsilent
