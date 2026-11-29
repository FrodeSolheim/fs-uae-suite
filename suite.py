#!/usr/bin/env python3
"""Makes the FS-UAE Suite bundles: FS-UAE 3, FS-UAE Launcher and FS-UAE 5 in one package.

The steps, in the order the bundle workflow (.github/workflows/bundles.yml) runs them:

    suite.py resolve --channel release|dev --output <manifest.json>
        Finds the newest version of each component for the channel on GitHub Releases (release:
        the newest published release; dev: the newer of that and the rolling "dev" pre-release),
        compares them with the suite's own current bundle of the channel, and writes the
        manifest: the components, their files and digests, the suite version and whether the
        bundle has changed.
    suite.py fetch <manifest.json> --platform windows --dir <downloads>
        Downloads the components' files for a platform and checks their SHA-256 digests.
    suite.py windows <manifest.json> --downloads <downloads> --work <dir> --output <dir>
        Merges the components' archives into the installation folder (renaming FS-UAE 3's
        FS-UAE.exe and FS-UAE.txt to FS-UAE-3.exe and FS-UAE-3.txt, and FS-UAE 5's README.txt to
        FS-UAE.txt) and compiles the installer with Inno Setup (ISCC), see
        "Docs/Windows installer.md". --wine runs ISCC with Wine on
        Linux; --no-compile stops before ISCC.
    suite.py finish <manifest.json> --dir <output>
        Adds Manifest.json and SHA256SUMS to the output directory.
    suite.py publish <manifest.json> --dir <output>
        Puts the files in a draft GitHub Release (release channel) or replaces the files of the
        rolling "dev" pre-release (dev channel), with the gh CLI.

Only the Python standard library is used. GitHub's API is used without authentication unless
GITHUB_TOKEN is set; the workflow sets it, which also lets resolve see the suite's draft releases.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

SUITE_REPO = "FrodeSolheim/fs-uae-suite"
SUITE_NAME = "FS-UAE Suite"
DEV_TAG = "dev"
ROOT = Path(__file__).resolve().parent

# The names of the suite's own files, per platform. The dev channel's files have fixed names
# (with "dev" for the version), so that their download links stay the same.
SUITE_FILES = {
    "windows": "FS-UAE-Suite_{version}_Windows_x86-64.exe",
}


@dataclass(frozen=True)
class Archive:
    """A component's release file for a platform, and how it goes into the merged folder."""

    # The file name; {version} is the version, or "dev" for the dev pre-release.
    name: str
    # The program at the top of the archive (the proxy that starts the real executable in
    # Libs/<triplet>/), which only the flat layout without a top folder has.
    program: str
    # Files at the top that get other names in the merged folder, if they are there.
    renames: dict[str, str]


@dataclass(frozen=True)
class Component:
    """A program in the suite and where its releases are."""

    key: str
    name: str
    # Where the releases are, in order; the newest release in any of them is used.
    release_repos: tuple[str, ...]
    # The release tags this component has (FrodeSolheim/fs-uae has both FS-UAE 3's and 5's).
    tag_pattern: str
    # Where the rolling "dev" pre-release is.
    dev_repo: str
    # The first release with the flat layout without a top folder, which the suite needs to merge
    # the components: older releases are skipped. (The dev pre-release is checked when merged.)
    min_version: str
    # The release file for each platform.
    files: dict[str, Archive]
    # The channels with this component.
    channels: tuple[str, ...] = ("release", "dev")


COMPONENTS = (
    Component(
        key="fs-uae-3",
        name="FS-UAE",
        # FS-UAE 3 is released from FrodeSolheim/fs-uae-3; until 3.2.35 it was released from
        # FrodeSolheim/fs-uae, where the releases up to 3.2.35 still are.
        release_repos=("FrodeSolheim/fs-uae-3", "FrodeSolheim/fs-uae"),
        tag_pattern=r"v3\.\d+\.\d+",
        dev_repo="FrodeSolheim/fs-uae-3",
        min_version="3.2.36",
        files={
            # FS-UAE.exe and FS-UAE.txt get FS-UAE 3's name, so that they are not mistaken for
            # FS-UAE 5's. Nothing depends on their names.
            "windows": Archive(
                name="FS-UAE_{version}_Windows_x86-64.zip",
                program="FS-UAE.exe",
                renames={"FS-UAE.exe": "FS-UAE-3.exe", "FS-UAE.txt": "FS-UAE-3.txt"},
            ),
        },
    ),
    Component(
        key="fs-uae-launcher",
        name="FS-UAE Launcher",
        release_repos=("FrodeSolheim/fs-uae-launcher",),
        tag_pattern=r"v3\.\d+\.\d+",
        dev_repo="FrodeSolheim/fs-uae-launcher",
        min_version="3.2.36",
        files={
            "windows": Archive(
                name="FS-UAE-Launcher_{version}_Windows_x86-64.zip",
                program="Launcher.exe",
                renames={},
            ),
        },
    ),
    Component(
        key="fs-uae-5",
        name="FS-UAE",
        release_repos=("FrodeSolheim/fs-uae",),
        tag_pattern=r"v5\.\d+\.\d+",
        dev_repo="FrodeSolheim/fs-uae",
        min_version="5.0.0",
        files={
            # Its program is FS-UAE.exe; its readme gets the program's name, as FS-UAE 3's and
            # FS-UAE Launcher's have (FS-UAE 5's dist may rename it so itself).
            "windows": Archive(
                name="FS-UAE-{version}-x86_64-w64-mingw32.zip",
                program="FS-UAE.exe",
                renames={"README.txt": "FS-UAE.txt"},
            ),
        },
        # Only in the dev bundle until FS-UAE 5 has a release; then in both.
        channels=("dev",),
    ),
)


def log(*args: Any) -> None:
    print(*args, file=sys.stderr, flush=True)


# --- GitHub ---------------------------------------------------------------------------------------


def _request(url: str, accept: str = "application/vnd.github+json") -> urllib.request.Request:
    headers = {"Accept": accept, "User-Agent": "fs-uae-suite"}
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith("https://api.github.com/"):
        headers["Authorization"] = f"Bearer {token}"
    return urllib.request.Request(url, headers=headers)


def api(path: str) -> Any:
    with urllib.request.urlopen(_request(f"https://api.github.com/{path}"), timeout=60) as f:
        return json.load(f)


def releases(repo: str) -> list[dict[str, Any]]:
    """The newest 100 releases of a repository (with drafts, if the token may see them)."""
    return api(f"repos/{repo}/releases?per_page=100")


def release_by_tag(repo: str, tag: str) -> dict[str, Any] | None:
    for release in releases(repo):
        if release["tag_name"] == tag:
            return release
    return None


def download_asset(asset: dict[str, Any], path: Path) -> None:
    """Downloads a release file through the API, which also works for draft releases."""
    request = _request(asset["url"], accept="application/octet-stream")
    with urllib.request.urlopen(request, timeout=600) as f, path.open("wb") as out:
        shutil.copyfileobj(f, out, 1024 * 1024)


def read_asset(asset: dict[str, Any]) -> bytes:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "asset"
        download_asset(asset, path)
        return path.read_bytes()


def asset_named(release: dict[str, Any], name: str) -> dict[str, Any] | None:
    for asset in release["assets"]:
        if asset["name"] == name:
            return asset
    return None


def asset_digest(asset: dict[str, Any], sums: dict[str, str]) -> str:
    """The SHA-256 digest GitHub has for the file, or the one in the release's SHA256SUMS."""
    digest = asset.get("digest") or ""
    if digest.startswith("sha256:"):
        return digest.removeprefix("sha256:")
    if asset["name"] in sums:
        return sums[asset["name"]]
    raise SystemExit(f"No SHA-256 digest for {asset['name']}")


def parse_sums(text: str) -> tuple[str | None, dict[str, str]]:
    """SHA256SUMS: the version (in the first line, "# <name> <version>") and each file's digest."""
    version = None
    sums = {}
    for line in text.splitlines():
        if line.startswith("#"):
            if version is None and line.split():
                version = line.split()[-1]
        elif line.strip():
            digest, name = line.split(maxsplit=1)
            sums[name.lstrip("*")] = digest
    return version, sums


# --- Versions -------------------------------------------------------------------------------------


def version_key(version: str) -> tuple[tuple[int, ...], int, str]:
    """Sorts 3.2.35 < 3.2.36-dev.20261127T1847+g... < 3.2.36."""
    m = re.match(r"(\d+(?:\.\d+)*)(.*)", version)
    if not m:
        return ((), 0, version)
    numbers = tuple(int(n) for n in m.group(1).split("."))
    rest = m.group(2)
    return (numbers, 0 if rest.startswith("-") else 1, rest)


def suite_version_base(now: datetime.datetime) -> str:
    """The date part of a suite version: YY.MM.DD (UTC)."""
    return now.strftime("%y.%m.%d")


def next_release_version(now: datetime.datetime, suite_releases: list[dict[str, Any]]) -> str:
    """YY.MM.DD, or YY.MM.DD.N (N = 2, 3, ...) when that day already has a published release.
    Drafts do not count: a new draft replaces them (see publish)."""
    base = suite_version_base(now)
    taken = {
        r["tag_name"].removeprefix("v")
        for r in suite_releases
        if not r["draft"] and r["tag_name"].startswith("v")
    }
    if base not in taken:
        return base
    n = 2
    while f"{base}.{n}" in taken:
        n += 1
    return f"{base}.{n}"


def dev_version(now: datetime.datetime) -> str:
    """YY.MM.DD-dev.HHMM (UTC)."""
    return f"{suite_version_base(now)}-dev.{now.strftime('%H%M')}"


def numeric_version(version: str) -> str:
    """A four-part numeric version for the Windows file version info: 26.11.28 -> 26.11.28.0,
    26.11.28.2 -> 26.11.28.2, 26.11.28-dev.1530 -> 26.11.28.1530."""
    m = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)(?:\.(\d+)|-dev\.(\d+))?", version)
    if not m:
        raise SystemExit(f"Not a suite version: {version}")
    last = m.group(4) or m.group(5) or "0"
    return ".".join([m.group(1), m.group(2), m.group(3), str(int(last))])


# --- resolve --------------------------------------------------------------------------------------


def resolve_release(component: Component) -> dict[str, Any] | None:
    """The newest published (not pre-release) release of the component that has every file and
    the flat layout (min_version or newer), or None."""
    best: dict[str, Any] | None = None
    for repo in component.release_repos:
        for release in releases(repo):
            tag = release["tag_name"]
            if release["draft"] or release["prerelease"]:
                continue
            if not re.fullmatch(component.tag_pattern, tag):
                continue
            version = tag.removeprefix("v")
            if version_key(version) < version_key(component.min_version):
                continue
            names = [a.name.format(version=version) for a in component.files.values()]
            if not all(asset_named(release, n) for n in names):
                continue
            if best is None or version_key(version) > version_key(best["version"]):
                best = {"version": version, "repo": repo, "tag": tag, "release": release}
    return best


def resolve_dev(component: Component) -> dict[str, Any] | None:
    release = release_by_tag(component.dev_repo, DEV_TAG)
    if release is None:
        return None
    sums_asset = asset_named(release, "SHA256SUMS")
    if sums_asset is None:
        return None
    version, _ = parse_sums(read_asset(sums_asset).decode())
    if not version:
        return None
    return {"version": version, "repo": component.dev_repo, "tag": DEV_TAG, "release": release}


def component_entry(component: Component, found: dict[str, Any]) -> dict[str, Any]:
    release = found["release"]
    file_version = DEV_TAG if found["tag"] == DEV_TAG else found["version"]
    sums: dict[str, str] = {}
    sums_asset = asset_named(release, "SHA256SUMS")
    if sums_asset is not None:
        _, sums = parse_sums(read_asset(sums_asset).decode())
    files = {}
    for platform, archive in component.files.items():
        name = archive.name.format(version=file_version)
        asset = asset_named(release, name)
        if asset is None:
            raise SystemExit(f"{found['repo']} {found['tag']} has no {name}")
        files[platform] = {
            "name": name,
            "url": asset["browser_download_url"],
            "sha256": asset_digest(asset, sums),
            "program": archive.program,
            "renames": archive.renames,
        }
    return {
        "name": component.name,
        "version": found["version"],
        "repo": found["repo"],
        "tag": found["tag"],
        "files": files,
    }


def current_suite_bundle(channel: str, suite_releases: list[dict[str, Any]]) -> dict | None:
    """The suite's current bundle of the channel: the dev pre-release, or the newest other release
    (a draft too, so that a bundle waiting to be published is not made again)."""
    for release in suite_releases:
        is_dev = release["tag_name"] == DEV_TAG
        if is_dev == (channel == "dev"):
            return release
    return None


def bundle_contents(manifest: dict[str, Any]) -> dict[str, Any]:
    """What decides whether a bundle has changed: each component's version and file digests."""
    return {
        key: {
            "version": c["version"],
            "files": {p: f["sha256"] for p, f in sorted(c["files"].items())},
        }
        for key, c in sorted(manifest["components"].items())
    }


def cmd_resolve(args: argparse.Namespace) -> None:
    now = datetime.datetime.now(datetime.timezone.utc)
    components = {}
    missing = []
    for component in COMPONENTS:
        if args.channel not in component.channels:
            log(f"{component.name} ({component.key}): not in the {args.channel} bundle")
            continue
        found = resolve_release(component)
        if args.channel == "dev":
            dev = resolve_dev(component)
            if dev is not None and (
                found is None or version_key(dev["version"]) > version_key(found["version"])
            ):
                found = dev
        if found is None:
            missing.append(component)
            log(f"{component.name}: no release with the flat layout ({component.min_version} or "
                "newer)")
            continue
        components[component.key] = component_entry(component, found)
        log(f"{component.name}: {found['version']} ({found['repo']} {found['tag']})")
    if missing and (args.channel == "dev" or args.force):
        raise SystemExit(f"No {args.channel} bundle without "
                         + " and ".join(c.name for c in missing))

    suite_releases = releases(SUITE_REPO)
    if args.channel == "dev":
        version = dev_version(now)
    else:
        version = next_release_version(now, suite_releases)
    manifest: dict[str, Any] = {
        "suite": SUITE_NAME,
        "channel": args.channel,
        "version": version,
        "created": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "components": components,
    }

    if missing:
        # Until every component has a release with the flat layout, there is no release bundle.
        manifest["changed"] = False
        manifest["missing"] = [c.key for c in missing]
        log(f"Suite {args.channel} bundle: none until there are releases of "
            + " and ".join(f"{c.name} {c.min_version}" for c in missing) + " or newer")
        write_resolved(args, manifest)
        return

    current = current_suite_bundle(args.channel, suite_releases)
    previous = None
    if current is not None:
        asset = asset_named(current, "Manifest.json")
        if asset is not None:
            previous = json.loads(read_asset(asset))
    changed = previous is None or bundle_contents(previous) != bundle_contents(manifest)
    if args.force:
        changed = True
    manifest["changed"] = changed
    if previous is not None:
        manifest["previous"] = {"version": previous["version"], "tag": current["tag_name"]}
    log(f"Suite {args.channel} bundle {version}: {'changed' if changed else 'unchanged'}"
        + (f" (current: {previous['version']})" if previous else " (no current bundle)"))

    write_resolved(args, manifest)


def write_resolved(args: argparse.Namespace, manifest: dict[str, Any]) -> None:
    Path(args.output).write_text(json.dumps(manifest, indent=2) + "\n")
    github_output = os.environ.get("GITHUB_OUTPUT")
    if args.github_output and github_output:
        with open(github_output, "a") as f:
            f.write(f"changed={'true' if manifest['changed'] else 'false'}\n")
            f.write(f"version={manifest['version']}\n")


# --- fetch ----------------------------------------------------------------------------------------


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load_manifest(path: str) -> dict[str, Any]:
    return json.loads(Path(path).read_text())


def cmd_fetch(args: argparse.Namespace) -> None:
    manifest = load_manifest(args.manifest)
    out = Path(args.dir)
    out.mkdir(parents=True, exist_ok=True)
    for key, component in manifest["components"].items():
        file = component["files"][args.platform]
        path = out / key / file["name"]
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists() or sha256_file(path) != file["sha256"]:
            log(f"Downloading {file['url']}")
            request = _request(file["url"], accept="application/octet-stream")
            with urllib.request.urlopen(request, timeout=600) as f, path.open("wb") as o:
                shutil.copyfileobj(f, o, 1024 * 1024)
        digest = sha256_file(path)
        if digest != file["sha256"]:
            path.unlink()
            raise SystemExit(f"{file['name']}: SHA-256 {digest}, expected {file['sha256']}")
        log(f"{file['name']}: OK")


# --- windows --------------------------------------------------------------------------------------


# The Launcher's folder in Libs, where FS-UAE Arcade's shortcut icon goes, next to
# fs-uae-launcher.exe.
LAUNCHER_LIBS = "Libs/x86_64-pc-windows-msvc"


def merge_archive(
    archive: Path, file: dict[str, Any], dest: Path, owners: dict[str, Any]
) -> None:
    """Extracts the archive into dest, giving the top-level files in file["renames"] their new
    names. A file that is in dest already (from another archive) must be identical. Fails on a path
    that would end up outside dest, an archive without file["program"] at the top (not the flat
    layout without a top folder), and a file that is in dest already with other contents. owners has
    the files in dest so far, by their case-folded paths (Windows paths are case-insensitive), with
    the archive each came from and its SHA-256 digest."""
    renames = file["renames"]
    with zipfile.ZipFile(archive) as z:
        members = []
        for info in z.infolist():
            name = info.filename
            parts = PurePosixPath(name).parts
            if name.startswith("/") or "\\" in name or ":" in name or ".." in parts or not parts:
                raise SystemExit(f"{archive.name}: unsafe path {name}")
            if not info.is_dir():
                members.append((info, parts))
        top = {parts[0] for _, parts in members if len(parts) == 1}
        if file["program"] not in top:
            raise SystemExit(f"{archive.name}: no {file['program']} at the top; FS-UAE Suite needs "
                             "the flat layout without a top folder")
        for info, parts in members:
            if len(parts) == 1:
                parts = (renames.get(parts[0], parts[0]),)
            path = "/".join(parts)
            data = z.read(info)
            digest = hashlib.sha256(data).hexdigest()
            owner = owners.get(path.casefold())
            if owner is not None:
                if owner[0] == archive.name:
                    raise SystemExit(f"{archive.name}: {path} is in it twice (after renaming)")
                if owner[1] != digest:
                    raise SystemExit(f"{path} differs in {owner[0]} and {archive.name}")
                continue  # The same file, from both
            owners[path.casefold()] = (archive.name, digest)
            target = dest.joinpath(*parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)


def add_file(dest: Path, path: str, data: bytes, owners: dict[str, Any]) -> None:
    """Adds one of the suite's own files to the merged folder (failing if a component has it)."""
    if path.casefold() in owners:
        owner = owners[path.casefold()][0]
        raise SystemExit(f"{path} is in {owner}, and is one of the suite's files")
    owners[path.casefold()] = (SUITE_NAME, hashlib.sha256(data).hexdigest())
    target = dest / path
    if not target.parent.is_dir():
        raise SystemExit(f"No {target.parent.relative_to(dest)} folder for {path}")
    target.write_bytes(data)


def versions_text(manifest: dict[str, Any]) -> str:
    lines = [f"{SUITE_NAME} {manifest['version']}", ""]
    for component in manifest["components"].values():
        lines.append(f"{component['name']} {component['version']}")
    return "\r\n".join(lines) + "\r\n"


def find_iscc() -> str | None:
    found = shutil.which("ISCC") or shutil.which("iscc")
    if found:
        return found
    for env in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"):
        base = os.environ.get(env)
        if not base:
            continue
        for sub in ("Inno Setup 6", "Programs/Inno Setup 6"):
            path = Path(base) / sub / "ISCC.exe"
            if path.exists():
                return str(path)
    return None


def winepath(path: Path) -> str:
    result = subprocess.run(["winepath", "-w", str(path)], check=True, text=True,
                            capture_output=True)
    return result.stdout.strip()


def cmd_windows(args: argparse.Namespace) -> None:
    manifest = load_manifest(args.manifest)
    work = Path(args.work).resolve()
    # The installation folder: the components' folders merged, and the suite's own files.
    system = work / "System"
    shutil.rmtree(system, ignore_errors=True)
    system.mkdir(parents=True)
    downloads = Path(args.downloads)
    owners: dict[str, Any] = {}
    for key, component in manifest["components"].items():
        file = component["files"]["windows"]
        archive = downloads / key / file["name"]
        if sha256_file(archive) != file["sha256"]:
            raise SystemExit(f"{archive}: wrong SHA-256 (run fetch again)")
        merge_archive(archive, file, system, owners)
        log(f"{component['name']} {component['version']}: {file['name']} -> System/")
    add_file(system, f"{LAUNCHER_LIBS}/fs-uae-arcade.ico",
             (ROOT / "windows" / "fs-uae-arcade.ico").read_bytes(), owners)
    add_file(system, "Versions.txt", versions_text(manifest).encode(), owners)

    output = Path(args.output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    version = manifest["version"]
    file_version = DEV_TAG if manifest["channel"] == "dev" else version
    base_name = SUITE_FILES["windows"].format(version=file_version).removesuffix(".exe")
    iss = ROOT / "windows" / "FS-UAE-Suite.iss"
    if args.wine:
        # ISCC under Wine (Linux), with the paths as Windows paths (Z:\...).
        if not args.iscc:
            raise SystemExit("--wine needs --iscc (the path of ISCC.exe in the Wine prefix)")
        prefix = ["wine", args.iscc]
        system_arg, output_arg, iss_arg = (winepath(p) for p in (system, output, iss))
    else:
        prefix = [args.iscc or find_iscc() or "ISCC.exe"]
        system_arg, output_arg, iss_arg = str(system), str(output), str(iss)
    command = [
        *prefix,
        f"/DSuiteVersion={version}",
        f"/DSuiteVersionInfo={numeric_version(version)}",
        f"/DSourceDir={system_arg}",
        f"/O{output_arg}",
        f"/F{base_name}",
        iss_arg,
    ]
    if args.no_compile:
        log("Not compiling; the command would be:")
        print(subprocess.list2cmdline(command))
        return
    log(subprocess.list2cmdline(command))
    subprocess.run(command, check=True)


# --- finish ---------------------------------------------------------------------------------------


def cmd_finish(args: argparse.Namespace) -> None:
    manifest = load_manifest(args.manifest)
    out = Path(args.dir)
    files = sorted(p for p in out.iterdir() if p.is_file() and p.name not in (
        "Manifest.json", "SHA256SUMS"))
    if not files:
        raise SystemExit(f"No files in {out}")
    manifest = {k: v for k, v in manifest.items() if k not in ("changed", "previous")}
    manifest["files"] = {p.name: sha256_file(p) for p in files}
    (out / "Manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    lines = [f"# {SUITE_NAME} {manifest['version']}"]
    lines += [f"{sha256_file(p)}  {p.name}" for p in files + [out / "Manifest.json"]]
    (out / "SHA256SUMS").write_text("\n".join(lines) + "\n")
    log((out / "SHA256SUMS").read_text())


# --- publish --------------------------------------------------------------------------------------


def release_notes(manifest: dict[str, Any]) -> str:
    lines = [f"{SUITE_NAME} {manifest['version']}, with:", ""]
    for c in manifest["components"].values():
        if c["tag"] == DEV_TAG:
            link = f"https://github.com/{c['repo']}/releases/tag/{DEV_TAG}"
            lines.append(f"- {c['name']} {c['version']} (development build, [{c['repo']}]({link}))")
        else:
            link = f"https://github.com/{c['repo']}/releases/tag/{c['tag']}"
            lines.append(f"- {c['name']} {c['version']} ([{c['repo']} {c['tag']}]({link}))")
    if manifest["channel"] == "dev":
        lines += [
            "",
            "The latest development bundle, replaced whenever a component has a new development "
            "build or release. Not for general use.",
        ]
    return "\n".join(lines) + "\n"


def gh(*args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["gh", *args], check=check, text=True, capture_output=True)


def cmd_publish(args: argparse.Namespace) -> None:
    manifest = load_manifest(args.manifest)
    out = Path(args.dir)
    files = sorted(str(p) for p in out.iterdir() if p.is_file())
    names = {Path(f).name for f in files}
    repo = os.environ.get("GH_REPO", SUITE_REPO)
    # The release title is the suite version alone (26.11.28, 26.11.28-dev.1530).
    title = manifest["version"]
    notes = out.parent / "release-notes.md"
    notes.write_text(release_notes(manifest))
    existing = api(f"repos/{repo}/releases?per_page=100")

    if manifest["channel"] == "dev":
        dev = next((r for r in existing if r["tag_name"] == DEV_TAG), None)
        if dev is None:
            gh("release", "create", DEV_TAG, "--repo", repo, "--prerelease", "--latest=false",
               "--title", title, "--notes-file", str(notes), *files)
        else:
            gh("release", "upload", DEV_TAG, "--repo", repo, "--clobber", *files)
            for asset in dev["assets"]:
                if asset["name"] not in names:
                    gh("release", "delete-asset", DEV_TAG, asset["name"], "--repo", repo, "--yes")
            gh("release", "edit", DEV_TAG, "--repo", repo, "--title", title,
               "--notes-file", str(notes))
        log(f"Replaced the files of the {DEV_TAG} pre-release with {SUITE_NAME} {title}")
        return

    tag = f"v{manifest['version']}"
    # A new bundle replaces bundles still waiting as drafts: only the newest is for publishing.
    for release in existing:
        if release["draft"] and release["tag_name"] != tag and release["tag_name"] != DEV_TAG:
            log(f"Deleting the older draft {release['tag_name']}")
            gh("api", "--method", "DELETE", f"repos/{repo}/releases/{release['id']}")
    draft = next((r for r in existing if r["tag_name"] == tag and r["draft"]), None)
    if draft is None:
        gh("release", "create", tag, "--repo", repo, "--draft", "--title", title,
           "--notes-file", str(notes), *files)
    else:
        gh("release", "upload", tag, "--repo", repo, "--clobber", *files)
        gh("release", "edit", tag, "--repo", repo, "--title", title, "--notes-file", str(notes))
    log(f"Made the draft release {tag}, to be checked and published by hand")


# --- main -----------------------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    sub = parser.add_subparsers(required=True)

    p = sub.add_parser("resolve", help="find the components' versions and write the manifest")
    p.add_argument("--channel", choices=["release", "dev"], required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--force", action="store_true", help="count the bundle as changed")
    p.add_argument("--github-output", action="store_true",
                   help="also write changed and version to $GITHUB_OUTPUT")
    p.set_defaults(func=cmd_resolve)

    p = sub.add_parser("fetch", help="download the components' files and check them")
    p.add_argument("manifest")
    p.add_argument("--platform", default="windows")
    p.add_argument("--dir", required=True)
    p.set_defaults(func=cmd_fetch)

    p = sub.add_parser("windows", help="make the Windows installer")
    p.add_argument("manifest")
    p.add_argument("--downloads", required=True)
    p.add_argument("--work", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--iscc", help="the path of ISCC.exe (found in the usual places otherwise)")
    p.add_argument("--no-compile", action="store_true", help="stop before running ISCC")
    p.add_argument("--wine", action="store_true", help="run ISCC with Wine (needs --iscc)")
    p.set_defaults(func=cmd_windows)

    p = sub.add_parser("finish", help="add Manifest.json and SHA256SUMS")
    p.add_argument("manifest")
    p.add_argument("--dir", required=True)
    p.set_defaults(func=cmd_finish)

    p = sub.add_parser("publish", help="put the bundle on GitHub Releases (needs gh)")
    p.add_argument("manifest")
    p.add_argument("--dir", required=True)
    p.set_defaults(func=cmd_publish)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
