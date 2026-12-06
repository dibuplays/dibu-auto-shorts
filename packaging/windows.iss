#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif
[Setup]
AppId={{A14DCAD1-16E4-4C28-9A1E-9A70C905CA8D}
AppName=Dibu Auto Shorts
AppVersion={#AppVersion}
AppPublisher=Dibu Plays
AppPublisherURL=https://www.youtube.com/@iDibuPlays
AppSupportURL=https://github.com/dibuplays/dibu-auto-shorts/issues
DefaultDirName={localappdata}\Programs\DibuAutoShorts
DefaultGroupName=Dibu Auto Shorts
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\dist\installer
OutputBaseFilename=DibuAutoShorts-Setup-{#AppVersion}-Windows-x64
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
LicenseFile=..\LICENSE
UninstallDisplayIcon={app}\DibuAutoShorts.exe
CloseApplications=yes

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked

[Files]
Source: "..\dist\DibuAutoShorts\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Dibu Auto Shorts"; Filename: "{app}\DibuAutoShorts.exe"
Name: "{autodesktop}\Dibu Auto Shorts"; Filename: "{app}\DibuAutoShorts.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\DibuAutoShorts.exe"; Description: "Open Dibu Auto Shorts"; Flags: nowait postinstall skipifsilent
