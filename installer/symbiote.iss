; Symbiote installer script (Inno Setup 6). Do not run this by hand: build_installer.bat fills in the version and paths.
; Everything the installer makes (build/ and dist/) is in .gitignore, so only this folder's four source files are in git.

#ifndef AppVersion
  #define AppVersion "0.0.0-dev"
#endif
#ifndef VersionNumeric
  #define VersionNumeric "0.0.0.0"
#endif
#ifndef BundleDir
  #define BundleDir "build\dev\bundle\Symbiote"
#endif
#ifndef OutDir
  #define OutDir "dist\dev"
#endif
#define AppName "Symbiote"
#define AppExe  "Symbiote.exe"

[Setup]
AppId={{1AFABCA6-7408-48ED-A8C0-0BADF9B34D9F}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=Prince Wayne
VersionInfoVersion={#VersionNumeric}
VersionInfoProductVersion={#VersionNumeric}
VersionInfoProductName={#AppName}
VersionInfoDescription={#AppName} Setup
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir={#OutDir}
OutputBaseFilename=Symbiote-Setup-{#AppVersion}
; the icon: the setup file itself, the wizard, and the "Apps & features" entry
SetupIconFile=..\src\assets\symbiote.ico
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName} {#AppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Put a Symbiote icon on the &Desktop"; GroupDescription: "Shortcuts:"
Name: "autostart";   Description: "&Start Symbiote when I sign in to Windows (quietly, in the background)"; GroupDescription: "Startup:"
Name: "lite";        Description: "&Lite mode: uses less CPU, memory and screen (good for small or slow laptops)"; GroupDescription: "This computer:"

[Files]
Source: "{#BundleDir}\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "..\src\assets\symbiote.ico"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"; IconFilename: "{app}\symbiote.ico"
Name: "{autodesktop}\{#AppName}";  Filename: "{app}\{#AppExe}"; IconFilename: "{app}\symbiote.ico"; Tasks: desktopicon
Name: "{userstartup}\{#AppName} (autostart)"; Filename: "{app}\{#AppExe}"; Parameters: "run"; IconFilename: "{app}\symbiote.ico"; Tasks: autostart

[Run]
Filename: "{app}\{#AppExe}"; Description: "Open Symbiote now"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{app}\{#AppExe}"; Parameters: "stop"; Flags: runhidden; RunOnceId: "StopSymbiote"

[Code]
function GetSystemMetrics(nIndex: Integer): Integer; external 'GetSystemMetrics@user32.dll stdcall';

procedure InitializeWizard;
begin
  { small screens (1366 px wide or less) get Lite ticked for them; they can untick it }
  if GetSystemMetrics(0) <= 1366 then WizardSelectTasks('lite') else WizardSelectTasks('!lite');
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var Code: Integer; Exe: String;
begin
  { stop a running Symbiote so its files can be replaced (an update keeps all your data) }
  Exe := ExpandConstant('{app}\{#AppExe}');
  if FileExists(Exe) then Exec(Exe, 'stop', '', SW_HIDE, ewWaitUntilTerminated, Code);
  Result := '';
end;

procedure CurStepChanged(CurStep: TSetupStep);
var Cfg: String;
begin
  if (CurStep = ssPostInstall) and WizardIsTaskSelected('lite') then
  begin
    { your recorded data lives in %USERPROFILE%\.symbiote and is never touched; an existing config.json is kept as it is }
    Cfg := ExpandConstant('{%USERPROFILE}\.symbiote\config.json');
    if not FileExists(Cfg) then
    begin
      ForceDirectories(ExtractFilePath(Cfg));
      SaveStringToFile(Cfg,
        '{"front_poll_seconds": 2.0, "front_heartbeat_seconds": 60, "input_move_poll_seconds": 0.25, ' +
        '"device_poll_seconds": 10.0, "programs_poll_seconds": 6.0, "mascot_fps": 3, "mascot_poll_seconds": 60, ' +
        '"max_dots_drawn": 1200, "max_links_drawn": 2500, "max_bolts": 150, "force_layout_max_nodes": 250, ' +
        '"star_layout_max_nodes": 2500, "hub_split_children": 80}', False);
    end;
  end;
end;
