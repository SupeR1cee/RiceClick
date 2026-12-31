"""Check architecture, allowed dependencies, resource locations and permissions."""

import subprocess as sp
import sys
from pathlib import Path

app = Path(sys.argv[1]).resolve()
content = app / "Contents"
fw = content / "Frameworks"
archs = set(sys.argv[2:] or ("arm64", "x86_64"))
assert app.is_dir() and fw.is_dir()
count = 0
for p in content.rglob("*"):
    if p.is_symlink():
        assert p.exists() and content in p.resolve().parents, p
        continue
    if p.is_dir():
        continue
    assert not (p.stat().st_mode & 0o002), p
    assert p.name not in (".DS_Store", ".env", ".git", "__pycache__"), p
    if p.suffix not in [".so", ".dylib"] and p.parent != content / "MacOS":
        continue
    count += 1
    present = set(sp.check_output(["lipo", "-archs", p], text=True).split())
    assert archs.issubset(present), (p, present)
    for line in sp.check_output(["otool", "-arch", "all", "-L", p], text=True).splitlines():
        if not line.startswith("\t"):
            continue
        dep = line.strip().split(" (compatibility")[0]
        if dep.startswith(("/System/Library/", "/usr/lib/")):
            continue
        if dep.startswith("@rpath/"):
            target = fw / dep[7:]
        elif dep.startswith("@loader_path/"):
            target = p.parent / dep[13:]
        elif dep.startswith("/DLC/PIL/.dylibs/") and Path(dep).name == p.name:
            continue
        else:
            raise ValueError((p, dep))
        assert target.is_file() and content in target.resolve().parents, (p, dep)
print("verified", count, "native objects, architectures", sorted(archs))
