"""Prepare public update metadata for a tagged release. No network or credentials."""

import json
import plistlib
import sys
from pathlib import Path

project = Path(__file__).resolve().parents[1]
release_dir = Path(sys.argv[1])
version = plistlib.loads((project / "src/Info.plist").read_bytes())["CFBundleShortVersionString"]
tag = "v" + version
root = "https://github.com/SupeR1cee/RiceClick/releases/tag/"
notes = (project / "docs/RELEASE.md").read_text("utf-8")
assert tag in notes and "## 这次更新" in notes and "## What's new" in notes
assets = []
for suffix in ("Windows-x64.zip", "macOS-universal.dmg"):
    name = f"RiceClick-{version}-{suffix}"
    size = (release_dir / name).stat().st_size
    assert size > 0 and name in notes
    assets.append({"name": name, "size": size})
payload = dict(
    tag_name=tag, html_url=root + tag, draft=False, prerelease=False, body=notes, assets=assets
)
out = release_dir / "RiceClick-update.json"
out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(out.name, out.stat().st_size)
