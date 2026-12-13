; The FS-UAE Suite installer for Windows: FS-UAE 3, FS-UAE Launcher (with FS-UAE Arcade) and, in the
; dev bundle, FS-UAE 5, installed for the current user without administrator rights. Compiled by
; suite.py windows, which assembles the files in SourceDir and passes the defines below; see
; "Docs/Windows installer.md".
;
; It installs over the FS-UAE 3.2.35 installer (made with dist/windows/installer, since removed, in
; FrodeSolheim/fs-uae-3), the older FS-UAE installers and its own earlier versions: keep AppId,
; DefaultDirName and DefaultGroupName as they are, and remove shortcuts that are renamed.

#ifndef SuiteVersion
  #error SuiteVersion is not defined (ISCC /DSuiteVersion=<version>)
#endif
#ifndef SuiteVersionInfo
  #error SuiteVersionInfo is not defined (ISCC /DSuiteVersionInfo=<a.b.c.d>)
#endif
#ifndef SourceDir
  #error SourceDir is not defined (ISCC /DSourceDir=<the merged installation folder>)
#endif

[Setup]
; The installation's identity, which must never change. The earlier installers had no AppId, so it
; was their AppName, "FS-UAE": the uninstall entry is the FS-UAE_is1 key in
; HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall, and Setup finds the previous
; installation (and its folder, UsePreviousAppDir) through it.
AppId=FS-UAE
AppName=FS-UAE
AppVersion={#SuiteVersion}
; Shown in the wizard and in Installed apps.
AppVerName=FS-UAE Suite {#SuiteVersion}
AppPublisher=Frode Solheim
AppPublisherURL=https://fs-uae.net/
VersionInfoVersion={#SuiteVersionInfo}
VersionInfoProductName=FS-UAE Suite
VersionInfoDescription=FS-UAE Suite Setup
; {userpf} is %LOCALAPPDATA%\Programs for a per-user installation. An existing installation is
; updated where it is (the 2.x installers used {localappdata}\fs-uae).
DefaultDirName={userpf}\FS-UAE
DefaultGroupName=FS-UAE
UninstallDisplayIcon={app}\Libs\x86_64-w64-mingw32\fs-uae-3.exe
SourceDir={#SourceDir}
; Overridden by suite.py (ISCC /O and /F).
OutputDir=.
OutputBaseFilename=FS-UAE-Suite_{#SuiteVersion}_Windows_x86-64
PrivilegesRequired=lowest
; The programs are x86-64 only. Not ArchitecturesInstallIn64BitMode: the earlier installers ran in
; 32-bit mode, and nothing here needs 64-bit mode.
ArchitecturesAllowed=x64compatible
ShowLanguageDialog=no
DisableDirPage=yes
DisableReadyPage=yes
DisableStartupPrompt=yes
DisableProgramGroupPage=yes

[Files]
; SourceDir: FS-UAE 3's and FS-UAE Launcher's folders merged (FS-UAE-3.exe, Launcher.exe, Libs\,
; Locale\, ...), with fs-uae-arcade.ico in Libs\x86_64-pc-windows-msvc and Versions.txt.
Source: "*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[InstallDelete]
; Libs, Locale, Resources, Licenses, and FS-UAE 5's Python and Extras, are replaced as a whole, so
; that no files of the previous version are left (the readmes and Versions.txt go with *.txt, and
; FS-UAE 5's FS-UAE.exe with fs-uae.exe, below; a bundle without FS-UAE 5 removes them).
; Plugins, where the user may have put FS-UAE 3's plugins, is left alone. The FS-UAE shortcut,
; FS-UAE 3's until the suite had FS-UAE 5, is FS-UAE 5's now (FS-UAE 3's is FS-UAE 3): it is
; removed, and made again when the bundle has FS-UAE 5. FS-UAE and Launcher are the folders of the
; 3.2.35 installer and the suite's first versions. The rest are what older installers (2.x and 3.0)
; put in the folder.
Type: files; Name: "{userprograms}\FS-UAE\FS-UAE Emulator.lnk"
Type: files; Name: "{group}\FS-UAE.lnk"
Type: filesandordirs; Name: "{app}\Libs"
Type: filesandordirs; Name: "{app}\Locale"
Type: filesandordirs; Name: "{app}\Resources"
Type: filesandordirs; Name: "{app}\Licenses"
Type: filesandordirs; Name: "{app}\Python"
Type: filesandordirs; Name: "{app}\Extras"
Type: filesandordirs; Name: "{app}\FS-UAE"
Type: filesandordirs; Name: "{app}\Launcher"
Type: filesandordirs; Name: "{app}\Emulator"
Type: filesandordirs; Name: "{app}\Game Center"
Type: filesandordirs; Name: "{app}\fs_uae_launcher"
Type: filesandordirs; Name: "{app}\fs_uae_workspace"
Type: filesandordirs; Name: "{app}\fsgs"
Type: filesandordirs; Name: "{app}\fsui"
Type: filesandordirs; Name: "{app}\game_center"
Type: filesandordirs; Name: "{app}\imageformats"
Type: filesandordirs; Name: "{app}\platforms"
Type: filesandordirs; Name: "{app}\share"
Type: files; Name: "{app}\cacert.pem"
Type: files; Name: "{app}\*.conf"
Type: files; Name: "{app}\*.dll"
Type: files; Name: "{app}\fs-uae.dat"
Type: files; Name: "{app}\fs-uae.exe"
Type: files; Name: "{app}\fs-uae.log"
Type: files; Name: "{app}\fs-uae-arcade.ico"
Type: files; Name: "{app}\fs-uae-device-helper.exe"
Type: files; Name: "{app}\fs-uae-launcher.exe"
Type: files; Name: "{app}\*.pyd"
Type: files; Name: "{app}\*.txt"
Type: files; Name: "{app}\*.zip"

; The real executables in Libs, which the shortcuts below start (the components' layout puts them
; there). Checked here, so that a component that moves its executable fails the build instead of
; giving a broken shortcut. (Forward slashes, which Windows takes, keep backslashes out of ISPP's
; strings.)
#if !FileExists(AddBackslash(SourceDir) + "Libs/x86_64-w64-mingw32/fs-uae-3.exe")
  #error The FS-UAE 3 executable Libs\x86_64-w64-mingw32\fs-uae-3.exe is not in the assembled folder
#endif
#if !FileExists(AddBackslash(SourceDir) + "Libs/x86_64-pc-windows-msvc/fs-uae-launcher.exe")
  #error The FS-UAE Launcher executable Libs\x86_64-pc-windows-msvc\fs-uae-launcher.exe is not in the assembled folder
#endif
#if FileExists(AddBackslash(SourceDir) + "FS-UAE.exe") && !FileExists(AddBackslash(SourceDir) + "Libs/x86_64-w64-mingw32/FS-UAE.exe")
  #error The FS-UAE 5 executable Libs\x86_64-w64-mingw32\FS-UAE.exe is not in the assembled folder
#endif

[Icons]
; The same names as before (except FS-UAE 3's, which was FS-UAE, now FS-UAE 5's), so that an update
; replaces the shortcuts instead of adding new ones. They start the real executables in Libs, not
; the proxies at the top (FS-UAE-3.exe, Launcher.exe and FS-UAE.exe, which stay for starting the
; programs from the folder): the programs set no AppUserModelID, so Windows groups taskbar buttons
; by executable, and a shortcut to a proxy pinned to the taskbar got a second button for the real
; executable's window. The working folder is the installation's, whatever the executable's folder.
Name: "{group}\FS-UAE 3"; Filename: "{app}\Libs\x86_64-w64-mingw32\fs-uae-3.exe"; WorkingDir: "{app}"
#if FileExists(AddBackslash(SourceDir) + "FS-UAE.exe")
; FS-UAE 5, in the dev bundle.
Name: "{group}\FS-UAE"; Filename: "{app}\Libs\x86_64-w64-mingw32\FS-UAE.exe"; WorkingDir: "{app}"
#endif
Name: "{group}\FS-UAE Launcher"; Filename: "{app}\Libs\x86_64-pc-windows-msvc\fs-uae-launcher.exe"; WorkingDir: "{app}"
Name: "{group}\FS-UAE Arcade"; Filename: "{app}\Libs\x86_64-pc-windows-msvc\fs-uae-launcher.exe"; Parameters: "--fs-uae-arcade"; WorkingDir: "{app}"; IconFilename: "{app}\Libs\x86_64-pc-windows-msvc\fs-uae-arcade.ico"
