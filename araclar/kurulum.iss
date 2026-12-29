; Windows kurulum dosyasi:  ISCC.exe araclar\kurulum.iss  ->  yayin\Kai-Setup.exe
[Setup]
AppId={{7C1E5B52-3D1A-4E0B-9C1F-6A2D4B8E9F31}
AppName=Kai
AppVerName=Kai
AppVersion=1.0.0
AppPublisher=kadiryigit35
DefaultDirName={autopf}\Kai
DefaultGroupName=Kai
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\yayin
OutputBaseFilename=Kai
Compression=lzma2
SolidCompression=yes
UninstallDisplayIcon={app}\kai.exe
SetupIconFile=D:\Kai\uygulama\windows\runner\resources\app_icon.ico

[Files]
Source: "..\uygulama\build\windows\x64\runner\Release\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Tasks]
Name: "masaustu"; Description: "Masaüstü kısayolu oluştur"

[Icons]
Name: "{group}\Kai"; Filename: "{app}\kai.exe"
Name: "{autodesktop}\Kai"; Filename: "{app}\kai.exe"; Tasks: masaustu

[Run]
Filename: "{app}\kai.exe"; Description: "Kai'yi başlat"; Flags: nowait postinstall skipifsilent
