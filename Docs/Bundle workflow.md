# Bundle workflow

How bundles are made and published: what `suite.py` and `.github/workflows/bundles.yml` rely on from the components, how they decide that a bundle has changed, the files they publish, and what the maintainer does by hand. The [README](../README.md) has the overview, and [Windows installer](Windows%20installer.md) the installer itself.

## What the suite relies on from the components

`suite.py` finds the components' files by name on GitHub Releases (`COMPONENTS` in `suite.py`). If a component changes any of the following, the suite stops finding it (`resolve` fails, or skips a release that lacks the files), so change `COMPONENTS` with it:

- **Release tags** `v<major>.<minor>.<patch>` (`v3.2.35`), matching the component's `tag_pattern` (`v3.x.y` for FS-UAE 3 and FS-UAE Launcher, `v5.x.y` for FS-UAE 5). A release must be published, not a draft or a pre-release. The newest 100 releases of each repository are looked at.
- **The first release with the flat layout without a top folder**, `min_version` (3.2.36 for FS-UAE 3 and FS-UAE Launcher): older releases are skipped, since they cannot be merged (see the archives' layout below). Until every component of the channel has such a release, there is no release bundle: `resolve --channel release` says so and counts the bundle as unchanged (with `--force`, it fails).
- **Where FS-UAE 3's releases are.** Both `FrodeSolheim/fs-uae-3` and `FrodeSolheim/fs-uae` are searched, and the newest `v3.*` release in either is used: the releases up to 3.2.35 are in `fs-uae`, later ones in `fs-uae-3`. `fs-uae`'s FS-UAE 5 releases (`v5.*`) do not match the pattern; they are FS-UAE 5's.
- **The channels a component is in** (`channels`): FS-UAE 5 is only in the dev channel until it has a release (then add `release`).
- **Release file names**: `FS-UAE_<version>_Windows_x86-64.zip`, `FS-UAE-Launcher_<version>_Windows_x86-64.zip` and FS-UAE 5's `FS-UAE-<version>-x86_64-w64-mingw32.zip`, and for Linux `FS-UAE_<version>_Linux_<arch>.tar.xz`, `FS-UAE-Launcher_<version>_Linux_<arch>.tar.xz` (`<arch>` is `x86-64` or `ARM64`) and `FS-UAE-<version>-<triplet>.tar.xz` (`x86_64-linux-gnu`, `aarch64-linux-gnu`), with the version as in the tag.
- **The dev pre-release**: a release with the tag `dev` in `fs-uae-3`, `fs-uae-launcher` and `fs-uae`, with the files under fixed names (`dev` for the version: `FS-UAE_dev_Windows_x86-64.zip`, `FS-UAE-Launcher_dev_Linux_ARM64.tar.xz`, `FS-UAE-dev-x86_64-w64-mingw32.zip` and so on) and a `SHA256SUMS` whose first line is `# <name> <version>`, such as `# FS-UAE 3.2.36-dev.20261127T1847+gff4e294a23`. The version is the last word of that line.
- **Versions** that sort as `<numbers>[-<suffix>]`: a version with a `-` suffix (a development version) sorts before the same numbers without one, so `3.2.35 < 3.2.36-dev.… < 3.2.36`. The dev channel uses the dev pre-release only when its version is newer than the newest release.
- **The archives' layout**: the flat layout, with no top folder in the zip: the program at the top (`FS-UAE.exe`, `Launcher.exe`, the proxies that start the real executables), the executables and libraries in `Libs/<triplet>/`, and `Locale/`, `Resources/`, `Licenses/` and the readme (`FS-UAE.txt`, `Launcher.txt`, `README.txt`). The zips are merged into one folder, with FS-UAE 3's `FS-UAE.exe` and `FS-UAE.txt` renamed `FS-UAE-3.exe` and `FS-UAE-3.txt`, and FS-UAE 5's `README.txt` renamed `FS-UAE.txt` (`program` and `renames` in `COMPONENTS`). `suite.py windows` refuses a zip without the program at the top (such as a dev build from before the flat layout, or with a top folder).
- **Shared files are identical.** FS-UAE 3 and FS-UAE 5 are both MinGW builds with their DLLs in `Libs/x86_64-w64-mingw32/`, where a dozen DLLs (GLib, zlib, libpng, libstdc++, libmpeg2, ...) are in both. A file in two zips is installed once if the two are identical, and `suite.py windows` fails if they differ. The components keep them identical: the same MSYS2 package versions (the snapshots in `od-fs/build/windows/msys2` of `fs-uae-3` and `fs-uae`), DLLs copied without stripping (which writes the time into them), and libmpeg2 built by the same `od-fs/build/windows/extra-libs.sh`, linked without a timestamp.
- **Digests**: GitHub's SHA-256 digest of each release file (the `digest` of the asset in the API, which GitHub has for files uploaded since mid-2025), or else the file's line in the release's `SHA256SUMS`. A file with neither is an error.

## Deciding that a bundle has changed

`suite.py resolve --channel <channel>` finds the components' versions and files as above, and the suite's current bundle of the channel:

- **dev**: the release with the tag `dev` in this repository.
- **release**: the newest other release, drafts included. Drafts are only listed for a token that may push to the repository, which is why the workflow's check job has `contents: write` (it changes nothing). Without the token, as when `resolve` is run locally, an unpublished draft is not seen, and the bundle counts as changed again.

The bundle has changed when the current bundle has no `Manifest.json`, or when any component's version or file digest differs from it. The suite version, the dates and the suite's own files do not count, so a change to `suite.py` or the installer script makes no new bundle by itself (a push to `main` forces a dev bundle, see below). `--force` counts the bundle as changed whatever it contains.

`resolve` writes the manifest with `changed` set, and the suite version the bundle would get:

- **release**: `YY.MM.DD` (UTC). If a published release of this repository already has that version, `.2`, `.3` and so on are added. Unpublished drafts do not count: they are replaced (see Publishing).
- **dev**: `YY.MM.DD-dev.HHMM` (UTC).

## Files

Every bundle has, besides the Windows installer and the [archives](Archives.md) (`FS-UAE-Suite_<version>_Windows_x86-64.zip`, `..._Linux_x86-64.tar.xz`, `..._Linux_ARM64.tar.xz`):

- **`Manifest.json`**: what the bundle is made of.
- **`SHA256SUMS`**: the SHA-256 digest of every file, `Manifest.json` included, after a first line `# FS-UAE Suite <version>` (the same format as the components' `SHA256SUMS`).

```json
{
  "suite": "FS-UAE Suite",
  "channel": "release",
  "version": "26.11.28",
  "created": "2026-11-28T11:38:05Z",
  "components": {
    "fs-uae-3": {
      "name": "FS-UAE",
      "version": "3.2.36",
      "repo": "FrodeSolheim/fs-uae-3",
      "tag": "v3.2.36",
      "files": {
        "windows": {
          "name": "FS-UAE_3.2.36_Windows_x86-64.zip",
          "url": "https://github.com/FrodeSolheim/fs-uae-3/releases/download/v3.2.36/FS-UAE_3.2.36_Windows_x86-64.zip",
          "sha256": "<sha256>",
          "program": "FS-UAE.exe",
          "renames": {"FS-UAE.exe": "FS-UAE-3.exe", "FS-UAE.txt": "FS-UAE-3.txt"}
        }
      }
    },
    "fs-uae-launcher": { "...": "..." }
  },
  "files": {
    "FS-UAE-Suite_26.11.28_Windows_x86-64.exe": "<sha256>"
  }
}
```

The keys of `components` (`fs-uae-3`, `fs-uae-launcher`, `fs-uae-5`) and of each component's `files` (the platform: `windows`, `linux-x86-64`, `linux-arm64`) are stable. `program` and `renames` are copied from `COMPONENTS`, for the step that merges the zips. For a component taken from its dev pre-release, `tag` is `dev`, `version` is the development version and `url` is the pre-release's fixed link, which later points to newer builds: the digest says which build the bundle has. `files` lists the bundle's own files (not `Manifest.json` and `SHA256SUMS`).

## The workflow

`bundles.yml` has four jobs:

1. **check** (Ubuntu) runs `resolve` for each channel and passes on the list of changed channels, and the manifests as an artifact (`manifests`, kept for 7 days). Nothing else runs when no channel has changed, which is what almost every scheduled run does.
2. **windows** (Windows, one job per changed channel) installs Inno Setup, then runs `fetch` and `windows`, and keeps the installer as an artifact (`bundle-windows-<channel>`).
3. **archives** (Ubuntu, one job per changed channel) runs `fetch` and `archives` for Windows and both Linux architectures, and keeps the archives as an artifact (`bundle-archives-<channel>`).
4. **publish** (Ubuntu, one job per changed channel) takes the channel's artifacts, runs `finish` (`Manifest.json` and `SHA256SUMS`) and `publish`. Only in `FrodeSolheim/fs-uae-suite`, and not for pull requests.

| Event | Channels | Published |
|---|---|---|
| Every hour (`schedule`, at 17 minutes past) | Both, when changed | Yes |
| Run workflow (`workflow_dispatch`) | Both, or the one chosen; with Force, even when unchanged | Yes |
| `repository_dispatch`, type `component-updated` | Both, when changed | Yes |
| Push to `main` | dev always (the suite's own files changed), release when changed | Yes |
| Pull request to `main` | dev always | No (artifact only) |

Runs are one at a time (the concurrency group `bundles`): a run waits for the one before it, and then sees the bundle that run published. GitHub keeps one waiting run per group; a newer one replaces it, which does no harm since each run checks everything again. Pull requests have groups of their own, and a newer push to a pull request cancels the older run.

## Publishing

`suite.py publish` uses the `gh` CLI with the workflow's token.

- **dev**: the files of the `dev` pre-release are replaced: the new files are uploaded over the old ones (same names), files that are no longer part of the bundle are deleted, and the title (the suite version, such as `26.11.28-dev.1530`) and notes are updated. If there is no `dev` pre-release, it is made, as a pre-release never marked as the latest release. The `dev` tag stays on the commit it was made on; it says nothing about the suite's code.
- **release**: a draft release `v<version>` with the files, titled with the version alone (`26.11.28`), with the components' versions and releases in the notes. Older unpublished drafts are deleted first: only the newest bundle is waiting to be published. If a draft with the same tag exists (a bundle made again the same day), its files and notes are replaced. Nothing is ever published by the workflow.

## What the maintainer does

**When a release draft appears** (after a component's release was published):

1. Download the installer from the draft and check it on Windows: see the checks under "Not done yet" in [Windows installer](Windows%20installer.md).
2. Edit the notes if wanted, and publish the release. Publishing creates the tag `v<version>` on `main`.
3. Update the download page of the website if it links the installer.

A draft can wait: until it is published, the hourly check sees it as the current bundle and makes nothing new, unless a component changes again, in which case the new draft replaces it.

**To make a bundle at once, or again**: Actions → Bundles → Run workflow, with the channel and, to make it even when nothing has changed, Force.

**When the schedule has stopped**: GitHub disables scheduled workflows in a public repository after 60 days without activity in it. It disables the whole workflow, so no bundles are made at all, also not from `repository_dispatch` events, until it is enabled again on the Actions tab (Bundles → Enable workflow).

## Making the components start the workflow

The hourly check is enough; a `repository_dispatch` event only makes bundles come sooner. A component's workflow cannot use its own `GITHUB_TOKEN` for this (it only has access to its own repository), so it needs a token for this repository:

1. Make a fine-grained personal access token with resource owner `FrodeSolheim`, access to `FrodeSolheim/fs-uae-suite` only, and the repository permission Contents: Read and write (what `POST /repos/{owner}/{repo}/dispatches` needs).
2. Add it as a secret, such as `SUITE_DISPATCH_TOKEN`, in each component's repository (`gh secret set SUITE_DISPATCH_TOKEN -R FrodeSolheim/<repository>`).
3. Send the event after the dev pre-release is updated (a job after `dev-release` in the component's dist workflow), and when a release is published (its release job only makes a draft, so this needs a workflow of its own, `on: release: types: [published]`):

```yaml
  notify-suite:
    name: Tell FS-UAE Suite
    needs: dev-release
    runs-on: ubuntu-24.04
    steps:
      - name: Send component-updated
        env:
          GH_TOKEN: ${{ secrets.SUITE_DISPATCH_TOKEN }}
        run: >-
          gh api repos/FrodeSolheim/fs-uae-suite/dispatches
          -f event_type=component-updated
          -f "client_payload[repository]=${{ github.repository }}"
```

The suite does not use the payload: it checks every component in either case. A token that expires or is revoked only makes the notifying job fail; the hourly check still makes the bundles.

## When something fails

- **A component is being updated during the run.** The dev pre-releases' files are replaced in place, so a zip downloaded while its build is replaced has another digest than `resolve` found: `fetch` fails, and the next run makes the bundle from the new build.
- **No release has the files.** If no published release of a component has every file and the flat layout (such as when the file names change), `resolve` makes no release bundle, and the dev channel uses the dev pre-release alone; with no dev pre-release either, `resolve --channel dev` fails.
- **A component's dev build is from before the flat layout without a top folder.** `suite.py windows` fails ("needs the flat layout without a top folder"), and the next run that finds the bundle changed tries again, once the component has a new dev build.
- **A shared DLL differs** ("... differs in ... and ..."): FS-UAE 3's and FS-UAE 5's MSYS2 snapshots have different versions of a package they both bundle, or a build changed how it copies or builds a DLL. Update the older snapshot to the same package versions (or both), and keep `extra-libs.sh` the same in both repositories.
- **One channel's installer or archives fail.** The publish job needs every windows and archives job, so neither channel is published in that run. The next run that finds the channels changed tries again; since nothing was published, that is the next scheduled run.
- **Publishing fails half-way.** The dev pre-release can be left with some new files and some old ones; `Manifest.json` and `SHA256SUMS` then do not match the installer until the next bundle. Run the workflow again with Force for the dev channel.

## Adding a component or a platform

- A **component** is an entry in `COMPONENTS` in `suite.py`: its release repositories, tag pattern, dev repository, first release with the flat layout, channels and, per platform, the file name, the program at its top and the files to rename. It is merged with the others, so a file with the same path as one of theirs must be identical to it. Each platform's installer must then handle its files (for Windows, the `[InstallDelete]` and `[Icons]` sections of `windows/FS-UAE-Suite.iss`).
- A **platform** is a key in each component's `files` (such as `linux-x86-64`), a name pattern in `ARCHIVE_FILES` (the archives job then makes its archive, if `Merged` can write its format), and for an installer or other package a `suite.py` command (`merge` merges the components for any platform) and a job in the workflow that runs it, whose artifact is named `bundle-<name>-<channel>`. `resolve` requires every component to have every platform's file, so a platform can only be added when all components have it.
