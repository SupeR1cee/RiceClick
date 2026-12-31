"""Make the matching source bundle for redistribution of native libraries."""

import zipfile

from download import CACHE, ROOT, WD, digest, fetch_all
from package import LOCK, VERSION


def bundle(folder):
    chosen = [
        d
        for d in LOCK
        if d["file"].endswith((".tar.gz", ".tar.xz")) and not d["file"].startswith("llvm-mingw-")
    ]
    paths = fetch_all(chosen)
    fetch_all([r for r in LOCK if r["file"].endswith((".LICENSE", ".txt"))])
    out = folder / ("RiceClick-" + VERSION + "-Windows-component-sources.zip")
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_STORED) as z:
        for p in paths:
            z.write(p, "src/" + p.name)
        for f in (WD / "build").iterdir():
            if f.is_file() and f.suffix in (".py", ".json", ".c", ".sh", ".manifest", ".rc", ".ico"):
                z.write(f, "windows/build/" + f.name)
        z.write(WD / "tests/shellproof.c", "windows/tests/shellproof.c")
        for f in (WD / "README.md", WD / "THIRD_PARTY.md", ROOT / "LICENSE"):
            z.write(f, f.name)
        for f in LOCK:
            if f["file"].endswith((".LICENSE", ".txt")):
                z.write(CACHE / f["file"], "notices/" + f["file"])
        for f in (ROOT / ".work/native/licenses").iterdir():
            z.write(f, "notices/media/" + f.name)
        z.writestr("SHA256SUMS", "".join(row["sha256"] + "  src/" + row["file"] + "\n" for row in chosen))
        z.writestr(
            "REBUILD.txt",
            """RiceClick for Windows | library source and build information

Unmodified upstream archives are in src/. The exact URLs and SHA-256 digests are in windows/build/native.lock.json. Use the matching full RiceClick source tree for the application, tests and launcher. The windows/build directory contains the build scripts used with this release.

To rebuild the audio and video components on Ubuntu 24.04 x64 or macOS with Python 3.12, CMake and make, copy the archives into .work/downloads/ in the RiceClick source tree. Run python3 windows/build/native.py. windows/build/media.sh shows the exact options and the build order for zlib, LAME, OpenH264 and the shared FFmpeg libraries. windows/build/speech.sh builds whisper.cpp. Rebuild modified components as needed, then run python3 windows/build/package.py --zip. The application invokes tools in the tools directory and uses the matching libraries there.

Qt Base, Qt SVG and PySide are dynamically loaded from runtime/packages. The Qt archives are provided for building compatible replacements. Use the Qt 6.10.2 source build and the matching PySide build instructions from the included source trees. See https://doc.qt.io/qt-6/build-sources.html and https://doc.qt.io/qtforpython-6/building_from_source/index.html . For pi-heif the separate libheif and libde265 sources are included following its bundled notices. Original wheels and hashes are listed in windows/build/wheels.lock.json. Replace shared libraries in runtime/packages with ABI-compatible versions, preserving the filenames that the corresponding extensions use.

Retain the original notices, license files and source-code rights when redistributing. These sources are optional for ordinary installation.
""",
        )
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None
        for row in chosen:
            import hashlib

            assert hashlib.sha256(z.read("src/" + row["file"])).hexdigest() == row["sha256"]
    print(out.name, out.stat().st_size, digest(out))


if __name__ == "__main__":
    bundle(ROOT / "dist" / ("RiceClick-" + VERSION))
