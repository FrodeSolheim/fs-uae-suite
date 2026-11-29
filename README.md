# FS-UAE Suite

Installers and bundles with FS-UAE 3, FS-UAE Launcher and FS-UAE 5 together, made from the programs' own releases. FS-UAE Arcade is part of FS-UAE Launcher, so it is in the suite too.

This repository has no program code of its own: it has the scripts and the workflow that take the components' release files from GitHub Releases, put them together, and publish the result here.

## Components

| Component | Releases from | Development builds from |
|---|---|---|
| FS-UAE 3 | `FrodeSolheim/fs-uae-3` (up to 3.2.35: `FrodeSolheim/fs-uae`, tags `v3.*`) | The `dev` pre-release of `FrodeSolheim/fs-uae-3` |
| FS-UAE Launcher | `FrodeSolheim/fs-uae-launcher` | The `dev` pre-release of `FrodeSolheim/fs-uae-launcher` |
| FS-UAE 5 | `FrodeSolheim/fs-uae` (tags `v5.*`; none yet) | The `dev` pre-release of `FrodeSolheim/fs-uae` |

FS-UAE 5 is installed next to FS-UAE 3 rather than instead of it: FS-UAE Launcher runs FS-UAE 3, and FS-UAE 5 does not load `.fs-uae` configurations yet. It is only in the dev bundle until it has a release. The three programs have the same flat layout, and are installed together in one folder. The components are listed in `COMPONENTS` in `suite.py`.

## Bundles

There are two channels:

- **Release**: the newest release of each component. A new release bundle is made when any component has a new release, as a draft GitHub Release (`v<version>`) to be checked and published by hand. A newer draft replaces one that was not published. The first release bundle needs FS-UAE 3 and FS-UAE Launcher 3.2.36 or newer, which have the layout the suite merges.
- **Dev**: the newest version of each component, development builds included (in practice, each component's `dev` pre-release). It is made whenever any component has a new development build or release, and replaces the files of this repository's rolling `dev` pre-release, whose download links stay the same (`https://github.com/FrodeSolheim/fs-uae-suite/releases/download/dev/FS-UAE-Suite_dev_Windows_x86-64.exe`).

Every bundle has `Manifest.json` (the suite version, and each component's version, repository, release and file digests) and `SHA256SUMS`, whose first line names the suite version.

### Versions

The components' versions differ, so the suite has a date-based version of its own: `YY.MM.DD` (UTC), such as `26.11.28`. A second release bundle on the same day gets `.2` (`26.11.28.2`), and so on. Dev bundles are `YY.MM.DD-dev.HHMM`, such as `26.11.28-dev.1530`. The components' versions are in the release notes, in `Manifest.json`, and in `Versions.txt` in the installed folder.

### When bundles are made

The bundle workflow (`.github/workflows/bundles.yml`) checks the components' releases every hour, and makes a bundle for a channel only when a component's version or files differ from the suite's current bundle of that channel. Checking from here needs no changes or secrets in the components' repositories, and finds releases however they were made (the components' releases are drafts published by hand). It can also be run by hand, and the components' workflows can start it at once with a `repository_dispatch` event.

[Bundle workflow](Docs/Bundle%20workflow.md) has the details: what the suite relies on from the components, how changes are detected, `Manifest.json`, publishing, what to do with a release draft, and setting up the `repository_dispatch` events.

## Formats

| Format | Status |
|---|---|
| Windows installer (Inno Setup), `FS-UAE-Suite_<version>_Windows_x86-64.exe` | First version, see [Windows installer](Docs/Windows%20installer.md) |
| Windows archive, `FS-UAE-Suite_<version>_Windows_x86-64.zip`, the installer's folder | First version, see [Archives](Docs/Archives.md) |
| Linux archives, `FS-UAE-Suite_<version>_Linux_x86-64.tar.xz` and `..._Linux_ARM64.tar.xz`, the components merged as in the installer | First version, see [Archives](Docs/Archives.md) |
| Flatpak | Planned |
| macOS `.dmg` | Planned, maybe |

## Running the steps

`suite.py` does every step and can be run locally (Python 3.10 or newer, standard library only). See `python3 suite.py --help` and the docstring at the top of the file:

```sh
python3 suite.py resolve --channel dev --output dev.json   # what the bundle would contain
python3 suite.py fetch dev.json --dir downloads            # download and check the files
python3 suite.py windows dev.json --downloads downloads --work work --output out
python3 suite.py finish dev.json --dir out                 # Manifest.json and SHA256SUMS
```

`publish` puts a bundle on GitHub Releases, and is meant for the workflow.
