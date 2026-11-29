# Windows installer

The Windows installer, `FS-UAE-Suite_<version>_Windows_x86-64.exe`, installs FS-UAE 3 and FS-UAE Launcher (with FS-UAE Arcade) for the current user, without administrator rights. It is made with [Inno Setup](https://jrsoftware.org/isinfo.php) 6 from `windows/FS-UAE-Suite.iss`, by `suite.py windows`.

## Installing over earlier versions

The installer replaces an installation made by the earlier FS-UAE installers: the FS-UAE 3.2.35 installer (`FS-UAE_3.2.35_Windows_x86-64.exe`, made by hand with `dist/windows/installer` in `FrodeSolheim/fs-uae-3`, since removed, and Inno Setup 6.5.2), and the 2.x and 3.0 installers before it, as well as the suite's own earlier versions. What makes that work, and must not change:

- **`AppId=FS-UAE`.** The earlier installers had no `AppId`, so Inno Setup used their `AppName`, `FS-UAE`. The installation is the uninstall entry `FS-UAE_is1` in `HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall`; with the same AppId, Setup finds the earlier installation, updates it in place and there is one entry in Installed apps. `AppName` is still `FS-UAE`; only `AppVerName`, what Installed apps and the wizard show, is now `FS-UAE Suite <version>`.
- **Per user, `PrivilegesRequired=lowest`**, as before, so that the entry is in `HKCU`, as the earlier one is. The installer runs in 32-bit mode as before (`ArchitecturesAllowed=x64compatible`, without `ArchitecturesInstallIn64BitMode`).
- **The folder.** `DefaultDirName={userpf}\FS-UAE` (`%LOCALAPPDATA%\Programs\FS-UAE`), as for 3.2.35. Setup reuses the earlier installation's folder (`UsePreviousAppDir`, the default), so an installation from a 2.x installer, in `%LOCALAPPDATA%\fs-uae`, is updated there. The folder page is not shown (`DisableDirPage=yes`).
- **The Start menu folder and shortcuts:** `FS-UAE` (`DefaultGroupName`), with `FS-UAE`, `FS-UAE Launcher` and `FS-UAE Arcade` (FS-UAE Launcher with `--fs-uae-arcade`), the same names as before, so that an update replaces them.

The folder's layout may change: the installer writes its shortcuts and the uninstall icon (`UninstallDisplayIcon`) again with the new paths, and `[InstallDelete]` removes what the earlier versions installed, so that nothing of the previous version is left:

- `Libs\`, `Locale\`, `Resources\` and `Licenses\`, and the readmes and `Versions.txt` (`*.txt`), the current layout's;
- `FS-UAE\` and `Launcher\`, the layout of the 3.2.35 installer and of the suite's first versions (FS-UAE 3 as a FS-UAE Launcher plugin next to the Launcher's folder);
- the files and folders the 2.x and 3.0 installers put directly in the installation folder.

`Plugins\` is never removed: the user may have put FS-UAE 3's plugins there (see below). `FS-UAE-3.exe` and `Launcher.exe` are replaced by the new ones.

Shortcuts the user made to the old executables (on the desktop, or pinned to the taskbar) stop working after an update from the old layout (`FS-UAE\Windows\x86-64\fs-uae.exe`, `Launcher\Windows\x86-64\fs-uae-launcher.exe`), once; the Start menu shortcuts are replaced. FS-UAE Launcher's own download moved its executable to `Libs\x86_64-pc-windows-msvc\` as well.

Installing the dev bundle replaces the installed release bundle and the other way round: they are one installation.

The user's files (`Documents\FS-UAE`) are never touched by installing or uninstalling.

## Layout

FS-UAE 3 and FS-UAE Launcher (3.2.36 and newer) have the same flat layout, and the installation folder is the contents of the two zips' top folders (`FS-UAE\` and `FS-UAE-Launcher\`) merged:

```
%LOCALAPPDATA%\Programs\FS-UAE\
    FS-UAE-3.exe                    FS-UAE 3's proxy (FS-UAE.exe in its zip), starts Libs\x86_64-w64-mingw32\fs-uae-3.exe
    Launcher.exe                    FS-UAE Launcher's proxy, starts Libs\x86_64-pc-windows-msvc\fs-uae-launcher.exe
    FS-UAE-3.txt, Launcher.txt      The readmes (FS-UAE 3's is FS-UAE.txt in its zip)
    Libs\x86_64-w64-mingw32\        FS-UAE 3: fs-uae-3.exe, fs-uae-device-helper.exe, fs-uae.dat and its DLLs
    Libs\x86_64-pc-windows-msvc\    FS-UAE Launcher: fs-uae-launcher.exe and _internal\; and fs-uae-arcade.ico
    Locale\                         fs-uae.mo and fs-uae-launcher.mo for each language
    Resources\                      FS-UAE Launcher's
    Licenses\                       FS-UAE 3's
    Plugins\                        Not installed: FS-UAE 3's plugins (CAPSImg, QEMU-UAE), if the user puts them here
    Versions.txt                    The suite version and the components' versions
    unins000.exe, unins000.dat      Inno Setup's uninstaller
```

FS-UAE Launcher finds FS-UAE 3 in its own installation, `fs-uae-3.exe` in `Libs\x86_64-w64-mingw32\` next to its own folder in `Libs` (`fsgs/plugins/pluginexecutablefinder.py`), so the two must be installed together. FS-UAE 3's `FS-UAE.exe` and `FS-UAE.txt` are renamed `FS-UAE-3.exe` and `FS-UAE-3.txt`, so that they are not mistaken for FS-UAE 5's (which may be installed later, in a folder of its own); the proxy starts a fixed path relative to its own folder, and nothing looks for it by name. FS-UAE 3 loads its plugins from the base directory (`Documents\FS-UAE\Plugins`) and then from `Plugins\` here. `fs-uae-arcade.ico` (from `windows/`) is the FS-UAE Arcade shortcut's icon, next to `fs-uae-launcher.exe` as before.

Unpacking the two zips into one folder by hand gives the same layout, without the renames.

## How it is made

`suite.py windows <manifest>`:

1. Checks the components' zips (downloaded by `suite.py fetch`) against the digests in the manifest.
2. Extracts the contents of each zip's top folder into `<work>/System`, renaming FS-UAE 3's `FS-UAE.exe` and `FS-UAE.txt` (`renames` in `COMPONENTS`), and adds `fs-uae-arcade.ico` and `Versions.txt`. It fails if a file would come from both zips (compared without case, as Windows does), if a path would end up outside the folder, and if a zip does not have the flat layout (no `FS-UAE.exe` or `Launcher.exe` at the top: a component older than 3.2.36, or a dev build from before the change).
3. Runs ISCC with the defines `SuiteVersion` (`AppVersion`), `SuiteVersionInfo` (the file version, numeric: `26.11.28` is `26.11.28.0`, `26.11.28-dev.1530` is `26.11.28.1530`) and `SourceDir` (the assembled folder), and the output folder and file name (`/O`, `/F`). A dev bundle's file is `FS-UAE-Suite_dev_Windows_x86-64.exe`.

The bundle workflow does this on a `windows-2025` runner, with Inno Setup 6.7.4 downloaded from its GitHub releases (`jrsoftware/issrc`), checked against a pinned SHA-256 digest and installed for the run.

Locally on Windows, install Inno Setup 6 (ISCC is found in the usual places, or pass `--iscc`). On Linux, Inno Setup runs under Wine (as the 3.2.35 installer was made): install it into a Wine prefix (`wine innosetup-6.7.4.exe /VERYSILENT /CURRENTUSER /DIR=C:\InnoSetup6`) and pass `--wine --iscc 'C:\InnoSetup6\ISCC.exe'`; the paths are given to ISCC as Windows paths (`winepath -w`). `--no-compile` stops before ISCC and prints the command.

## Not done yet

- **Code signing.** The installer and the programs are not signed, so Windows SmartScreen warns about the installer until it has a reputation. The 3.2.35 installer was not signed either.
- **Testing in CI.** The workflow compiles the installer, but does not install it. Things to check by hand on Windows, and later in a test: a clean installation; installing over the 3.2.35 installer's installation and over an installation from the suite's first versions (one entry in Installed apps, the shortcuts and the uninstall icon replaced, `FS-UAE\` and `Launcher\` gone, a `Plugins\` folder kept); installing over a 2.x installation in `%LOCALAPPDATA%\fs-uae`; that FS-UAE Launcher finds FS-UAE; that the shortcuts start the programs (the FS-UAE Arcade shortcut through `Launcher.exe` with `--fs-uae-arcade`); uninstalling.
- **File associations.** The 2.x installers associated `.fs-uae` files with FS-UAE (`Fengestad.FS-UAE.Config.1` in `HKCU\Software\Classes`); the 3.2.35 installer did not, and neither does this one.
- **FS-UAE 5.** When it is added, it gets a folder of its own (such as `FS-UAE 5\`) and shortcut, next to FS-UAE 3's files.
- **Windows on ARM.** There are only x86-64 builds of the components.
