; Instalador de IUSer (Inno Setup 6)
; Lo arma GitHub automáticamente; también se puede compilar a mano con ISCC.exe.
; No necesita permisos de administrador: se instala para el usuario actual.

#ifndef MyAppVersion
  #define MyAppVersion "0.6"
#endif
#define MyAppName "IUSer"
#define MyAppPublisher "Dr. Nicolás Schroh"
#define MyAppExeName "IUSer.exe"

[Setup]
AppId={{6F2B1C4E-8A1D-4E7B-9C5A-1D2E3F4A5B6C}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=..\dist_instalador
OutputBaseFilename=IUSer-Instalador-{#MyAppVersion}
SetupIconFile=..\assets\favicon.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "Crear un acceso directo en el escritorio"; GroupDescription: "Accesos directos:"

[Files]
Source: "..\dist\IUSer\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Abrir IUSer ahora"; Flags: nowait postinstall skipifsilent

; Los datos del usuario (base, backups, escritos) viven en %APPDATA%\IUSer y en Documentos\IUSer:
; desinstalar el programa NO los borra.
