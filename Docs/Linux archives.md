# Linux archives

The Linux archives, `FS-UAE-Suite_<version>_Linux_x86-64.tar.xz` and `FS-UAE-Suite_<version>_Linux_ARM64.tar.xz`, have FS-UAE 3, FS-UAE Launcher (with FS-UAE Arcade) and, in the dev bundle, FS-UAE 5 in one folder, as the [Windows installer](Windows%20installer.md) installs them. They are made by `suite.py linux` from the components' Linux archives of the same architecture.

## Layout

As the components' archives, the archive has no top folder: unpack it into a folder of its own.

```
FS-UAE-3                    FS-UAE 3's proxy (FS-UAE in its archive), starts Libs/<triplet>/fs-uae-3
Launcher                    FS-UAE Launcher's proxy, starts Libs/<triplet>/fs-uae-launcher
FS-UAE                      FS-UAE 5 (dev bundle), with its libraries in Libs/<triplet>
FS-UAE-3.txt, Launcher.txt  The readmes (FS-UAE 3's is FS-UAE.txt in its archive)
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

The triplet is `x86_64-linux-gnu` or `aarch64-linux-gnu`. FS-UAE Launcher finds `fs-uae-3` in its own folder in `Libs` (it looks for `fs-uae-3` before `fs-uae`). The renames are the installer's, for the same reason: FS-UAE 5 has `FS-UAE` at the top. FS-UAE 3 and FS-UAE 5 both bundle some libraries (GLib, libmpeg2, PCRE2, libpng, zlib, all from Ubuntu 24.04), which are identical and in the archive once, as on Windows (see "Shared files are identical" in [Bundle workflow](Bundle%20workflow.md)); FS-UAE Launcher's libraries stay in its `_internal/`, so FS-UAE 3 and 5 do not use them.

The archives do not install anything (no desktop files or icons): run the programs from the folder. The components' system requirements apply (glibc 2.39 or newer: Ubuntu 24.04, Debian 13, Fedora 40 or newer).

## How it is made

`suite.py linux <manifest> --platform linux-x86-64 --platform linux-arm64 --downloads <dir> --output <dir>`, after `suite.py fetch` with the same platforms:

1. Checks the components' `.tar.xz` files against the digests in the manifest.
2. Merges them, with the renames (`renames` in `COMPONENTS`), as for the installer: it fails if a file that is in more than one archive differs (contents, or whether it is executable), if a path or a symbolic link would point outside the folder, and if an archive does not have the flat layout without a top folder (no `FS-UAE` or `Launcher` at the top). The files keep their permissions and times; symbolic links stay links.
3. Adds `Versions.txt` and writes the `.tar.xz`, with the files at the top, in sorted order and owned by root. A dev bundle's files are `FS-UAE-Suite_dev_Linux_<arch>.tar.xz`.

The bundle workflow does this in the linux job, on Ubuntu (the archives are only repacked, so one runner makes both architectures).
