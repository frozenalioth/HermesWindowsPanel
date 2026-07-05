; Hermes Windows Panel 安装脚本
; 使用方法：在 Inno Setup 中打开此文件，点"编译"

[Setup]
AppName=Hermes Windows Panel
AppVersion=1.0
AppPublisher=玉衡飞雪
AppPublisherURL=https://github.com/frozenalioth/HermesWindowsPanel
DefaultDirName={autopf}\Hermes Windows Panel
DefaultGroupName=Hermes Windows Panel
OutputDir=.
OutputBaseFilename=Hermes Windows Panel Setup
Compression=lzma
SolidCompression=yes
UninstallDisplayIcon={app}\Hermes Windows Panel.exe
SetupIconFile=hermes_icon.ico

[Files]
Source: "dist\Hermes Windows Panel.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\Hermes Windows Panel"; Filename: "{app}\Hermes Windows Panel.exe"
Name: "{group}\卸载 Hermes Windows Panel"; Filename: "{uninstallexe}"
Name: "{commondesktop}\Hermes Windows Panel"; Filename: "{app}\Hermes Windows Panel.exe"

[Run]
Filename: "{app}\Hermes Windows Panel.exe"; Description: "运行 Hermes Windows Panel"; Flags: nowait postinstall skipifsilent
