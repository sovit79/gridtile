; GridTile installer - per-user (no admin), Inno Setup 6
; Build: ISCC.exe installer\gridtile.iss
; Source tree: dist\GridTile\ (PyInstaller onedir)

#define MyAppName "GridTile"
#define MyAppVersion "1.3.4"
#define MyAppPublisher "sovit79"
#define MyAppURL "https://github.com/sovit79/gridtile"
#define MyAppExeName "GridTile.exe"

[Setup]
AppId={{8F4D0B2E-6C1A-4A57-9E2B-2D5A71GRID01}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
DefaultDirName={localappdata}\Programs\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
DisableWelcomePage=no
LicenseFile=..\LICENSE
OutputDir=..\build
OutputBaseFilename=GridTile-Setup-{#MyAppVersion}
SetupIconFile=..\assets\gridtile.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppName}
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
WizardImageFile=..\assets\setup-logo.png
Compression=lzma2/max
SolidCompression=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "korean"; MessagesFile: "compiler:Languages\Korean.isl"

[Tasks]
Name: "autostart"; Description: "Start {#MyAppName} when I sign in"; GroupDescription: "Behaviour:"; Flags: unchecked

[Files]
Source: "..\dist\GridTile\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\Uninstall {#MyAppName}"; Filename: "{uninstallexe}"

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; \
    ValueType: string; ValueName: "{#MyAppName}"; \
    ValueData: """{app}\{#MyAppExeName}"""; Flags: uninsdeletevalue; \
    Tasks: autostart

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch {#MyAppName}"; \
    Flags: nowait postinstall skipifsilent

[UninstallRun]
; stop the running app so the uninstall can delete the files
Filename: "taskkill.exe"; Parameters: "/IM {#MyAppExeName} /F"; \
    Flags: runhidden; RunOnceId: "KillGridTile"
