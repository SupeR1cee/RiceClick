"""Audit a locally assembled release against this checkout and the tested app."""

import hashlib
import os
import plistlib
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
APP = ROOT / "build/RiceClick.app"
INFO = plistlib.loads((APP / "Contents/Info.plist").read_bytes())
VERSION = INFO["CFBundleShortVersionString"]
PREFIX = "RiceClick-" + VERSION
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "dist" / PREFIX).resolve()


def check(*args, cwd=ROOT):
    subprocess.run(args, cwd=cwd, check=True)


def compare_bundle(candidate):
    def entries(bundle):
        items = {}
        for path in bundle.rglob("*"):
            if path.name == ".DS_Store":
                continue
            rel = path.relative_to(bundle)
            if path.is_symlink():
                assert bundle in path.resolve().parents, path
                items[rel] = ("link", os.readlink(path))
            elif path.is_file():
                digest = hashlib.sha256(path.read_bytes()).digest()
                items[rel] = ("file", digest, bool(path.stat().st_mode & 0o111))
        return items

    # Compare with a known, tested, locally built app before launching any command.
    assert entries(candidate) == entries(APP), "The mounted app differs from the local build"
    check("codesign", "--verify", "--deep", "--strict", candidate)


expected = {
    PREFIX + "-macOS-universal.dmg",
    PREFIX + "-source.zip",
    PREFIX + "-media-sources.zip",
    "RELEASE.md",
}
manifest = (OUT / "SHA256SUMS").read_text().splitlines()
assert len(manifest) == len(expected)
for line in manifest:
    digest, name = line.split("  ", 1)
    if name.startswith("./"):
        name = name[2:]
    assert name in expected
    expected.remove(name)
    assert hashlib.sha256((OUT / name).read_bytes()).hexdigest() == digest, name
assert not expected
assert (OUT / "RELEASE.md").read_bytes() == (ROOT / "docs/RELEASE.md").read_bytes()
with zipfile.ZipFile(OUT / (PREFIX + "-source.zip")) as arc:
    assert arc.testzip() is None
    files = {s[len(PREFIX) + 1 :]: s for s in arc.namelist() if not s.endswith("/")}
    gitpaths = subprocess.check_output(["git", "ls-files", "-z"]).decode().strip("\0").split("\0")
    assert len(files) == len(gitpaths) and set(files) == set(gitpaths)
    for rel, name in files.items():
        assert name.startswith(PREFIX + "/")
        assert (ROOT / rel).read_bytes() == arc.read(name), rel
        if rel.endswith(".sh"):
            assert (arc.getinfo(name).external_attr >> 16) & 0o111
with zipfile.ZipFile(OUT / (PREFIX + "-media-sources.zip")) as arc:
    assert arc.testzip() is None
    for source in ("lame-3.100.tar.gz", "ffmpeg-8.1.4.tar.xz"):
        assert arc.read(source) == (ROOT / ".work/downloads" / source).read_bytes()
    assert arc.read("scripts/media-runtime.sh") == (ROOT / "scripts/media-runtime.sh").read_bytes()
print("PASS checksums, source archive, executable scripts and matching media source", flush=True)
dmg = OUT / (PREFIX + "-macOS-universal.dmg")
check("hdiutil", "verify", "-quiet", dmg)
with tempfile.TemporaryDirectory(prefix="RiceClick-DMG-") as td:
    mount = Path(td).resolve() / "image"
    mount.mkdir()
    check("hdiutil", "attach", "-quiet", "-readonly", "-nobrowse", "-noautoopen", "-mountpoint", mount, dmg)
    try:
        assert os.readlink(mount / "Applications") == "/Applications"
        assert (mount / "Read Me 请先阅读.txt").read_bytes() == (ROOT / "docs/INSTALL.txt").read_bytes()
        app = mount / "RiceClick.app"
        compare_bundle(app)
        check(app / "Contents/MacOS/RiceClick", "--self-test")
    finally:
        check("hdiutil", "detach", "-quiet", mount)
print("PASS read-only DMG, drag target, exact app content, code signature and launch")
