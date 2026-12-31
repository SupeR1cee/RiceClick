"""Verify the packaged Finder services and support for both output generations."""

import json
import plistlib
import subprocess
import sys
import tempfile
from pathlib import Path

app = Path(sys.argv[1]).resolve()
contents = app / "Contents"
info = plistlib.loads((contents / "Info.plist").read_bytes())
assert app.name == "RiceClick.app"
assert "SupeR1cee" in info["NSHumanReadableCopyright"]
assert "SupeR1cee" in (contents / "Resources/licenses/RiceClick-MIT.txt").read_text()
assert (
    info["CFBundleShortVersionString"]
    == plistlib.loads(Path("src/Info.plist").read_bytes())["CFBundleShortVersionString"]
)
assert not plistlib.loads(Path("src/Info.plist").read_bytes())["RiceRepository"]
assert (contents / "Resources/Mascot.png").read_bytes() == Path("src/assets/Mascot.png").read_bytes()
assert (contents / "Resources/RiceClickApp.icns").read_bytes() == Path("src/assets/RiceBox.icns").read_bytes()
for document in ("Guide.txt", "使用说明.txt", "licenses/README.txt"):
    assert (contents / "Resources" / document).stat().st_size > 500

assert info["CFBundleIdentifier"] == "cn.ricelab.riceclick"
for key in ["CFBundleName", "CFBundleDisplayName", "CFBundleExecutable"]:
    assert info[key] == "RiceClick"
assert (contents / "MacOS" / "RiceClick").is_file()
res = contents / "Resources"
assert (res / (info["CFBundleIconFile"] + ".icns")).is_file()
assert (
    {
        d["UTTypeIdentifier"]
        for key in ["UTExportedTypeDeclarations", "UTImportedTypeDeclarations"]
        for d in info[key]
    }
    >= set(info["CFBundleDocumentTypes"][0]["LSItemContentTypes"])
    == {"cn.ricelab.riceclick.recipe", "cn.ricelab.ricebox.recipe"}
)
for lang in ["zh-Hans", "en"]:
    strings = json.loads(
        subprocess.check_output(
            ["plutil", "-convert", "json", "-o", "-", res / (lang + ".lproj") / "ServicesMenu.strings"]
        )
    )
    for svc in info["NSServices"]:
        menu = svc["NSMenuItem"]
        assert svc["NSPortName"] == "RiceClick" and strings[menu["default"]] == menu[lang]
assert info["NSServices"][0]["NSMenuItem"]["zh-Hans"] == "RiceClick 米粒右键"


def request(**kwargs):
    ans = json.loads(
        subprocess.check_output([contents / "MacOS" / "RiceEngine"], input=json.dumps(kwargs).encode())
    )
    assert not ans.get("error"), ans
    return ans


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    for name in ["RiceBox-old", "RiceClick-new"]:
        (root / name).mkdir()
        (root / name / "ignored.txt").write_text("excluded")
    (root / "source.txt").write_text("keep")
    req = dict(paths=[tmp], steps=[{"op": "names", "arg": "demo_{n}"}])
    pre = request(mode="preview", **req)
    assert pre["count"] == 1
    result = request(mode="run", parent=tmp, sig=pre["sig"], **req)
    assert Path(result["out"]).name.startswith("RiceClick-")
    assert request(mode="preview", **req)["count"] == 1
print("PASS RiceClick identity, Chinese and English Services, legacy actions and result folders")
