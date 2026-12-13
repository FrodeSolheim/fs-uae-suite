# Windows installer

The Windows installer, `FS-UAE-Suite_<version>_Windows_x86-64.exe`, installs FS-UAE 3, FS-UAE Launcher (with FS-UAE Arcade) and, in the dev bundle, FS-UAE 5 for the current user, without administrator rights. It is made with [Inno Setup](https://jrsoftware.org/isinfo.php) 6 from `windows/FS-UAE-Suite.iss`, by `suite.py windows`.

## Installing over earlier versions

The installer replaces an installation made by the earlier FS-UAE installers: the FS-UAE 3.2.35 installer (`FS-UAE_3.2.35_Windows_x86-64.exe`, made by hand with `dist/windows/installer` in `FrodeSolheim/fs-uae-3`, since removed, and Inno Setup 6.5.2), and the 2.x and 3.0 installers before it, as well as the suite's own earlier versions. What makes that work, and must not change:

- **`AppId=FS-UAE`.** The earlier installers had no `AppId`, so Inno Setup used their `AppName`, `FS-UAE`. The installation is the uninstall entry `FS-UAE_is1` in `HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall`; with the same AppId, Setup finds the earlier installation, updates it in place and there is one entry in Installed apps. `AppName` is still `FS-UAE`; only `AppVerName`, what Installed apps and the wizard show, is now `FS-UAE Suite <version>`.
- **Per user, `PrivilegesRequired=lowest`**, as before, so that the entry is in `HKCU`, as the earlier one is. The installer runs in 32-bit mode as before (`ArchitecturesAllowed=x64compatible`, without `ArchitecturesInstallIn64BitMode`).
- **The folder.** `DefaultDirName={userpf}\FS-UAE` (`%LOCALAPPDATA%\Programs\FS-UAE`), as for 3.2.35. Setup reuses the earlier installation's folder (`UsePreviousAppDir`, the default), so an installation from a 2.x installer, in `%LOCALAPPDATA%\fs-uae`, is updated there. The folder page is not shown (`DisableDirPage=yes`).
- **The Start menu folder:** `FS-UAE` (`DefaultGroupName`).

The shortcuts in it are `FS-UAE 3`, `FS-UAE Launcher`, `FS-UAE Arcade` (FS-UAE Launcher with `--fs-uae-arcade`) and, when FS-UAE 5 is in the bundle, `FS-UAE` (FS-UAE 5). An update replaces shortcuts with the same names. `FS-UAE` was FS-UAE 3's shortcut until the suite had FS-UAE 5: `[InstallDelete]` removes it, and the installer makes it again, for FS-UAE 5, when the bundle has FS-UAE 5 (only then, ISPP's `FileExists` on FS-UAE 5's `FS-UAE.exe` in the assembled folder). So after an update from an earlier installation, `FS-UAE` starts FS-UAE 5 (or is gone, in a bundle without it), and FS-UAE 3 is `FS-UAE 3`.

The shortcuts start the real executables in `Libs\<triplet>\` (`fs-uae-3.exe`, `FS-UAE.exe` and `fs-uae-launcher.exe`), with the installation's folder as the working folder, not the proxies at the top, which stay for starting the programs from the folder (as in the `.zip`). The programs set no AppUserModelID, so Windows groups taskbar buttons by executable: a shortcut to a proxy, pinned to the taskbar, got a second button for the window of the real executable. The uninstall icon is FS-UAE 3's real executable too. The paths are the components' internal layout, so the installer script checks when it is compiled (ISPP's `FileExists`) that the executables are where the shortcuts expect them: a component that moves its executable fails the build.

The folder's layout may change: the installer writes its shortcuts and the uninstall icon (`UninstallDisplayIcon`) again with the new paths, and `[InstallDelete]` removes what the earlier versions installed, so that nothing of the previous version is left:

- `Libs\`, `Locale\`, `Resources\`, `Licenses\`, FS-UAE 5's `Python\` and `Extras\` and `FS-UAE.exe`, and the readmes and `Versions.txt` (`*.txt`), the current layout's (so installing a release bundle over a dev bundle removes FS-UAE 5);
- `FS-UAE\` and `Launcher\`, the layout of the 3.2.35 installer and of the suite's first versions (FS-UAE 3 as a FS-UAE Launcher plugin next to the Launcher's folder);
- the files and folders the 2.x and 3.0 installers put directly in the installation folder.

`Plugins\` is never removed: the user may have put FS-UAE 3's plugins there (see below). `FS-UAE-3.exe` and `Launcher.exe` are replaced by the new ones.

Shortcuts the user made to the old executables (on the desktop, or pinned to the taskbar) stop working after an update from the old layout (`FS-UAE\Windows\x86-64\fs-uae.exe`, `Launcher\Windows\x86-64\fs-uae-launcher.exe`), once; the Start menu shortcuts are replaced. FS-UAE Launcher's own download moved its executable to `Libs\x86_64-pc-windows-msvc\` as well.

Installing the dev bundle replaces the installed release bundle and the other way round: they are one installation.

The user's files (`Documents\FS-UAE`) are never touched by installing or uninstalling.

## Layout

FS-UAE 3, FS-UAE Launcher (3.2.36 and newer) and FS-UAE 5 have the same flat layout, without a top folder in their zips, and the installation folder is the zips merged:

```
%LOCALAPPDATA%\Programs\FS-UAE\
    FS-UAE-3.exe                    FS-UAE 3's proxy, starts Libs\x86_64-w64-mingw32\fs-uae-3.exe
    Launcher.exe                    FS-UAE Launcher's proxy, starts Libs\x86_64-pc-windows-msvc\fs-uae-launcher.exe
    FS-UAE.exe                      FS-UAE 5's proxy (dev bundle), starts Libs\x86_64-w64-mingw32\FS-UAE.exe
    FS-UAE-3.txt, Launcher.txt      The readmes
    FS-UAE.txt                      FS-UAE 5's readme (README.txt in its zip)
    Libs\x86_64-w64-mingw32\        FS-UAE 3: fs-uae-3.exe, fs-uae-device-helper.exe, fs-uae.dat and its DLLs;
                                    FS-UAE 5: FS-UAE.exe, its DLLs and its Python home (lib\)
    Libs\x86_64-pc-windows-msvc\    FS-UAE Launcher: fs-uae-launcher.exe and _internal\; and fs-uae-arcade.ico
    Locale\                         fs-uae.mo and fs-uae-launcher.mo for each language
    Python\                         FS-UAE 5's Python code (FS-UAE.zip)
    Resources\                      FS-UAE Launcher's, and FS-UAE 5's (Fonts\, Images\, ...)
    Licenses\                       FS-UAE 3's
    Extras\                         FS-UAE 5's (an example Portable.ini)
    Plugins\                        Not installed: FS-UAE 3's plugins (CAPSImg, QEMU-UAE), if the user puts them here
    Versions.txt                    The suite version and the components' versions
    unins000.exe, unins000.dat      Inno Setup's uninstaller
```

FS-UAE Launcher finds FS-UAE 3 in its own installation, `fs-uae-3.exe` in `Libs\x86_64-w64-mingw32\` next to its own folder in `Libs` (`fsgs/plugins/pluginexecutablefinder.py`), so the two must be installed together. It looks for `fs-uae-3.exe` before `fs-uae.exe`, so it starts FS-UAE 3 although FS-UAE 5's `FS-UAE.exe` is in the same folder. FS-UAE 3's proxy and readme are `FS-UAE-3.exe` and `FS-UAE-3.txt` in its own zip, so that they are not mistaken for FS-UAE 5's, which has `FS-UAE.exe` at the top. FS-UAE 3 and FS-UAE 5 share `Libs\x86_64-w64-mingw32\`, and the DLLs both bundle are installed once: they must be identical, which `suite.py` checks (see "Shared files are identical" in [Bundle workflow](Bundle%20workflow.md)). FS-UAE 3 loads its plugins from the base directory (`Documents\FS-UAE\Plugins`) and then from `Plugins\` here. `fs-uae-arcade.ico` (from `windows/`) is the FS-UAE Arcade shortcut's icon, next to `fs-uae-launcher.exe` as before.

Unpacking FS-UAE 3's and FS-UAE Launcher's zips into one folder by hand gives the same layout. (FS-UAE 5's does not go there by hand: it has `FS-UAE.exe` at the top too.)

## How it is made

`suite.py windows <manifest>`:

1. Checks the components' zips (downloaded by `suite.py fetch`) against the digests in the manifest.
2. Extracts each zip into `<work>/System`, renaming FS-UAE 5's `README.txt` to `FS-UAE.txt` (`renames` in `COMPONENTS`), and adds `fs-uae-arcade.ico` and `Versions.txt`. A file in more than one zip (compared without case, as Windows does) is extracted once if the copies are identical; it fails if they differ, if a path would end up outside the folder, and if a zip does not have the flat layout without a top folder (no `FS-UAE-3.exe`, `Launcher.exe` or `FS-UAE.exe` at the top: a component older than 3.2.36, or a dev build from before the change).
3. Runs ISCC with the defines `SuiteVersion` (`AppVersion`), `SuiteVersionInfo` (the file version, numeric: `26.11.28` is `26.11.28.0`, `26.11.28-dev.1530` is `26.11.28.1530`) and `SourceDir` (the assembled folder), and the output folder and file name (`/O`, `/F`). A dev bundle's file is `FS-UAE-Suite_dev_Windows_x86-64.exe`.

The bundle workflow does this on a `windows-2025` runner, with Inno Setup 6.7.4 downloaded from its GitHub releases (`jrsoftware/issrc`), checked against a pinned SHA-256 digest and installed for the run.

Locally on Windows, install Inno Setup 6 (ISCC is found in the usual places, or pass `--iscc`). On Linux, Inno Setup runs under Wine (as the 3.2.35 installer was made): install it into a Wine prefix (`wine innosetup-6.7.4.exe /VERYSILENT /CURRENTUSER /DIR=C:\InnoSetup6`) and pass `--wine --iscc 'C:\InnoSetup6\ISCC.exe'`; the paths are given to ISCC as Windows paths (`winepath -w`). `--no-compile` stops before ISCC and prints the command.

## Not done yet

- **Code signing.** The installer and the programs are not signed, so Windows SmartScreen warns about the installer until it has a reputation. The 3.2.35 installer was not signed either.
- **Testing in CI.** The workflow compiles the installer, but does not install it. Things to check by hand on Windows, and later in a test: a clean installation; installing over the 3.2.35 installer's installation and over an installation from the suite's first versions (one entry in Installed apps, the shortcuts and the uninstall icon replaced, `FS-UAE\` and `Launcher\` gone, a `Plugins\` folder kept); installing over a 2.x installation in `%LOCALAPPDATA%\fs-uae`; that FS-UAE Launcher finds FS-UAE; that the shortcuts start the programs (the FS-UAE Arcade shortcut through `fs-uae-launcher.exe` with `--fs-uae-arcade`), and that a shortcut pinned to the taskbar and the program's window share one taskbar button; uninstalling.
- **File associations.** The 2.x installers associated `.fs-uae` files with FS-UAE (`Fengestad.FS-UAE.Config.1` in `HKCU\Software\Classes`); the 3.2.35 installer did not, and neither does this one.
- **FS-UAE 5 in the release bundle**, when it has a release (add `release` to its `channels`).
- **Windows on ARM.** There are only x86-64 builds of the components.
