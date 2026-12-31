"""Prepare the public release feed. No network or credentials are needed."""

import argparse
import json
import plistlib
import re
import xml.etree.ElementTree as ET
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
ROOT = "https://github.com/SupeR1cee/RiceClick/releases/tag/"
SUFFIX = {"macos": "macOS-universal.dmg", "windows": "Windows-x64.zip"}


def package(version, platform):
    return f"RiceClick-{version}-{SUFFIX[platform]}"


def previous_for(path, platform, current):
    # Keep one flat record for the platform that is not being released.
    info = json.loads(Path(path).read_text("utf-8"))
    candidates = []
    for row in [info, *info.get("previous_platform_releases", [])]:
        if not isinstance(row, dict):
            continue
        tag = row.get("tag_name")
        if not isinstance(tag, str) or not re.fullmatch(r"v[0-9]{1,7}\.[0-9]{1,7}\.[0-9]{1,7}", tag):
            continue
        if row.get("draft") is not False or row.get("prerelease") is not False:
            continue
        if row.get("html_url") != ROOT + tag or not isinstance(row.get("body"), str):
            continue
        parts = tuple(map(int, tag[1:].split(".")))
        if parts >= tuple(map(int, current.split("."))):
            continue
        name = package(tag[1:], platform)
        for asset in row.get("assets", []):
            if (
                isinstance(asset, dict)
                and asset.get("name") == name
                and asset.get("state", "uploaded") == "uploaded"
                and type(asset.get("size")) is int
                and asset["size"] > 0
            ):
                prior = {k: row[k] for k in ("tag_name", "html_url", "draft", "prerelease", "body")}
                prior["assets"] = [{"name": name, "size": asset["size"]}]
                candidates.append((parts, prior))
    if not candidates:
        raise ValueError("No verified previous installer for " + platform)
    return max(candidates, key=lambda pair: pair[0])[1]


def write_feed(folder, platforms, previous, version, notes):
    tag = "v" + version
    if not re.fullmatch(r"v[0-9]{1,7}\.[0-9]{1,7}\.[0-9]{1,7}", tag):
        raise ValueError("Invalid release version")
    if tag not in notes or "## 这次更新" not in notes or "## What's new" not in notes:
        raise ValueError("Check release tag and bilingual notes")
    assets = []
    for platform in platforms:
        name = package(version, platform)
        size = (folder / name).stat().st_size
        if size <= 0 or name not in notes:
            raise ValueError("Check installer and release links for " + name)
        assets.append({"name": name, "size": size})
    payload = dict(
        tag_name=tag, html_url=ROOT + tag, draft=False, prerelease=False, body=notes, assets=assets
    )
    missing = set(SUFFIX) - set(platforms)
    if missing:
        if not previous:
            raise ValueError("Pass --previous with the last official RiceClick-update.json")
        payload["previous_platform_releases"] = [
            previous_for(previous, key, version) for key in sorted(missing)
        ]
    out = folder / "RiceClick-update.json"
    serialized = (json.dumps(payload, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if len(serialized) > 1_000_000:
        raise ValueError("Release information exceeds the application limit")
    out.write_bytes(serialized)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--platform", choices=["both", "macos", "windows"], default="both")
    parser.add_argument("--previous", type=Path)
    args = parser.parse_args()
    platforms = list(SUFFIX) if args.platform == "both" else [args.platform]
    versions = set()
    if "macos" in platforms:
        versions.add(plistlib.loads((PROJECT / "src/Info.plist").read_bytes())["CFBundleShortVersionString"])
    if "windows" in platforms:
        identity = ET.parse(PROJECT / "windows/build/launcher.manifest").find("{*}assemblyIdentity")
        versions.add(identity.attrib["version"].rsplit(".", 1)[0])
    if len(versions) != 1:
        parser.error("Platform versions differ. Publish a single platform or align their versions.")
    notes = (PROJECT / "docs/RELEASE.md").read_text("utf-8")
    out = write_feed(args.folder, platforms, args.previous, versions.pop(), notes)
    print(out.name, out.stat().st_size)


if __name__ == "__main__":
    main()
