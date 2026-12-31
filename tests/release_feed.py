"""Exercise release feeds for both platforms, including two consecutive single-platform updates."""

import json
import runpy
import tempfile
from pathlib import Path

module = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/release-info.py"))
write = module["write_feed"]
package = module["package"]


def fixture(base, version, platforms, previous=None):
    folder = base / version
    folder.mkdir()
    names = [package(version, p) for p in platforms]
    for n in names:
        (folder / n).write_bytes(b"example")
    notes = "v" + version + "\n## 这次更新\n- 功能更新\n## What's new\n- Release\n" + "\n".join(names)
    return write(folder, platforms, previous, version, notes)


with tempfile.TemporaryDirectory() as temp:
    base = Path(temp)
    initial = fixture(base, "1.1.2", ["macos", "windows"])
    last = fixture(base, "1.2.0", ["macos"], initial)
    last = fixture(base, "1.2.1", ["macos"], last)
    obj = json.loads(last.read_bytes())
    prior = obj["previous_platform_releases"]
    assert len(prior) == 1 and prior[0]["tag_name"] == "v1.1.2"
    assert prior[0]["assets"][0]["name"] == package("1.1.2", "windows")
    assert "previous_platform_releases" not in prior[0]
    win = fixture(base, "1.2.2", ["windows"], last)
    obj = json.loads(win.read_bytes())
    assert obj["previous_platform_releases"][0]["tag_name"] == "v1.2.1"
    assert obj["previous_platform_releases"][0]["assets"][0]["name"] == package("1.2.1", "macos")
    assert len(json.loads(fixture(base, "1.3.0", ["macos", "windows"]).read_bytes())["assets"]) == 2
    for i, row in enumerate(("missing", "draft", "foreign", "incomplete")):
        old = json.loads(initial.read_bytes())
        if row == "draft":
            old["draft"] = True
        elif row == "foreign":
            old["html_url"] = "https://example.invalid/v1.1.2"
        elif row == "incomplete":
            old["assets"][0]["state"] = "starter"
        else:
            old["assets"] = []
        try:
            first = base / f"{row}.json"
            first.write_text(json.dumps(old), encoding="utf-8")
            fixture(base, "1.4." + str(i), ["windows"], first)
        except ValueError:
            continue
        raise AssertionError("Untrusted or incomplete fallback accepted")
print("PASS combined and platform-specific feeds, retained compatible versions, origin and asset checks")
