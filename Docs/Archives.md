# Archives

Besides the [Windows installer](Windows%20installer.md), each bundle has archives with FS-UAE 3, FS-UAE Launcher (with FS-UAE Arcade) and, in the dev bundle, FS-UAE 5 in one folder, laid out as the installer installs them, for unpacking anywhere (also as a portable installation, with a `Portable.ini` next to the programs):

- `FS-UAE-Suite_<version>_Windows_x86-64.zip`: the installer's folder.
- `FS-UAE-Suite_<version>_Linux_x86-64.tar.xz` and `FS-UAE-Suite_<version>_Linux_ARM64.tar.xz`.

They are made by `suite.py archives` from the components' archives for the same platform. As the components' archives, they have no top folder: unpack them into a folder of their own.

## Windows

The `.zip` has the same files as the [installer's folder](Windows%20installer.md#layout), with `FS-UAE-3.exe`, `Launcher.exe` and (dev bundle) FS-UAE 5's `FS-UAE.exe` at the top, but nothing is installed: no shortcuts, no uninstaller and no entry in Installed apps. `fs-uae-arcade.ico` is there too (in `Libs\x86_64-pc-windows-msvc\`), for a FS-UAE Arcade shortcut made by hand (`Launcher.exe --fs-uae-arcade`). Unpacking it over an earlier version leaves files that are no longer part of the suite: unpack it into an empty folder.

## Linux

```
FS-UAE-3                    FS-UAE 3's proxy, starts Libs/<triplet>/fs-uae-3
Launcher                    FS-UAE Launcher's proxy, starts Libs/<triplet>/fs-uae-launcher
FS-UAE                      FS-UAE 5 (dev bundle), with its libraries in Libs/<triplet>
FS-UAE-3.txt, Launcher.txt  The readmes
FS-UAE.txt                  FS-UAE 5's readme (README.txt in its archive)
Libs/<triplet>/             fs-uae-3, fs-uae-device-helper, fs-uae.dat and FS-UAE 3's libraries;
                            fs-uae-launcher and _internal/ (the Launcher's libraries);
                            FS-UAE 5's libraries and its Python home (lib/)
Locale/                     fs-uae.mo and fs-uae-launcher.mo for each language
Python/                     FS-UAE 5's Python code (FS-UAE.zip)
Resources/                  FS-UAE Launcher's, and FS-UAE 5's
Licenses/                   FS-UAE 3's
Extras/                     FS-UAE 5's (an example Portable.ini)
Versions.txt                The suite version and the components' versions
```

The triplet is `x86_64-linux-gnu` or `aarch64-linux-gnu`. FS-UAE Launcher finds `fs-uae-3` in its own folder in `Libs` (it looks for `fs-uae-3` before `fs-uae`). FS-UAE 3's proxy and readme are named `FS-UAE-3` in its own archive, so that they are not mistaken for FS-UAE 5's `FS-UAE`, as on Windows. FS-UAE 3 and FS-UAE 5 both bundle some libraries (GLib, libmpeg2, PCRE2, libpng, zlib, all from Ubuntu 24.04), which are identical and in the archive once, as on Windows (see "Shared files are identical" in [Bundle workflow](Bundle%20workflow.md)); FS-UAE Launcher's libraries stay in its `_internal/`, so FS-UAE 3 and 5 do not use them.

The archives do not install anything (no desktop files or icons): run the programs from the folder. The components' system requirements apply (glibc 2.39 or newer: Ubuntu 24.04, Debian 13, Fedora 40 or newer).

## How they are made

`suite.py archives <manifest> --platform windows --platform linux-x86-64 --platform linux-arm64 --downloads <dir> --output <dir>`, after `suite.py fetch` with the same platforms:

1. Checks the components' `.zip` and `.tar.xz` files against the digests in the manifest.
2. Merges them, with the renames (`renames` in `COMPONENTS`), as for the installer (it is the same code): it fails if a file that is in more than one archive differs (contents, or whether it is executable), if a path or a symbolic link would point outside the folder, and if an archive does not have the flat layout without a top folder (no `FS-UAE-3(.exe)`, `Launcher(.exe)` or `FS-UAE(.exe)` at the top). The files keep their permissions and times; on Linux, symbolic links stay links.
3. Adds `Versions.txt` (with Windows line endings in the `.zip`) and, for Windows, `fs-uae-arcade.ico`, and writes the archive, with the files at the top in sorted order (the `.tar.xz` owned by root). A dev bundle's files are `FS-UAE-Suite_dev_Windows_x86-64.zip` and `FS-UAE-Suite_dev_Linux_<arch>.tar.xz`.

The bundle workflow does this in the archives job, on Ubuntu: the archives are only repacked, so one runner makes all three.
