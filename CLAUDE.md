# CLAUDE.md

FS-UAE Suite bundles FS-UAE 3, FS-UAE Launcher (with FS-UAE Arcade) and FS-UAE 5 (in the dev bundle, until it has a release) into installers and archives (the Windows installer, a Windows `.zip`, and Linux `.tar.xz` archives for x86-64 and ARM64), made from the components' GitHub releases and dev pre-releases. The repository has no program code of its own: `suite.py` does every step, `.github/workflows/bundles.yml` runs it, and `windows/FS-UAE-Suite.iss` is the Windows installer (Inno Setup 6).

## Read first

- `README.md`: the components, the channels (release and dev), the suite's date-based versions and the formats.
- `Docs/Bundle workflow.md`: what the suite relies on from the components, how a changed bundle is detected, `Manifest.json`, publishing, and what the maintainer does by hand. Read it before changing `suite.py` or the workflow.
- `Docs/Windows installer.md`: the installer, and what keeps it installing over the earlier FS-UAE installers. Read it before changing `windows/FS-UAE-Suite.iss`.
- `Docs/Archives.md`: the Windows `.zip` and the Linux archives.

## Rules

- **The Windows installer's identity never changes**: `AppId=FS-UAE`, per-user installation (`PrivilegesRequired=lowest`), `DefaultDirName` and `DefaultGroupName`. Changing any of them breaks updating existing installations. The layout inside the folder may change, when `[InstallDelete]` removes the earlier layout's files (never `Plugins\`) and the shortcuts and `UninstallDisplayIcon` follow; a shortcut may be renamed when `[InstallDelete]` removes the old one.
- **The workflow never publishes a release**: release bundles are drafts for the maintainer. Only the `dev` pre-release is replaced automatically.
- **Keep the docs in step** with `suite.py`, the workflow and the installer script when changing them, and the docstring at the top of `suite.py` with its commands.
- `suite.py` uses only the Python standard library, and runs with Python 3.10 or newer on Linux, macOS and Windows.

## Testing

Every step up to compiling the installer runs locally, against the real releases (GitHub's API without a token allows 60 requests an hour; set `GITHUB_TOKEN` for more). Put the output outside the repository:

```sh
python3 suite.py resolve --channel dev --output "$OUT/dev.json"
python3 suite.py fetch "$OUT/dev.json" --dir "$OUT/downloads"
python3 suite.py windows "$OUT/dev.json" --downloads "$OUT/downloads" --work "$OUT/work" --output "$OUT/out" --no-compile
python3 suite.py fetch "$OUT/dev.json" --platform linux-x86-64 --platform linux-arm64 --dir "$OUT/downloads"
python3 suite.py archives "$OUT/dev.json" --platform windows --platform linux-x86-64 --platform linux-arm64 --downloads "$OUT/downloads" --output "$OUT/out"
```

To compile the installer on Linux, run Inno Setup under Wine (needs an x86-64 host): see "How it is made" in `Docs/Windows installer.md`. Check a changed workflow with [actionlint](https://github.com/rhysd/actionlint).

## Markdown

One line per paragraph and per list item (no hard wrapping). Document names are in sentence case with spaces (`Windows installer.md`), linked with `%20` for the spaces.
