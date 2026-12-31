"""Create a portable, self-contained x64 directory from pinned distribution inputs."""

import json
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

from download import CACHE, ROOT, WD, digest, fetch_all, wheels

VERSION = "1.1.1"
TITLE = "RiceClick"
BUILD = ROOT / "build/windows"
APP = BUILD / TITLE
NATIVE = ROOT / ".work/native"
LOCK = json.loads((WD / "build/native.lock.json").read_text("utf-8"))
PINS = {i["file"]: i for i in LOCK}
PYTHON = next(n for n in PINS if n.startswith("python-"))
MODELS = ["ggml-base-q5_1.bin", "u2netp.onnx"]
NOTICES = [f for f in PINS if f.endswith((".txt", ".LICENSE"))]
qt_keep = {
    "Qt6Core.dll",
    "Qt6Gui.dll",
    "Qt6Widgets.dll",
    "Qt6Svg.dll",
    "Qt6Network.dll",
    "Qt6PrintSupport.dll",
    "pyside6.abi3.dll",
    "QtCore.pyd",
    "QtGui.pyd",
    "QtWidgets.pyd",
    "QtSvg.pyd",
    "QtNetwork.pyd",
    "QtPrintSupport.pyd",
}


def keep(name):
    path = PurePosixPath(name)
    if name.startswith("PySide6/"):
        if name.startswith(
            (
                "PySide6/plugins/platforms/qwindows.dll",
                "PySide6/plugins/platforms/qoffscreen.dll",
                "PySide6/plugins/imageformats/qjpeg.dll",
                "PySide6/plugins/imageformats/qico.dll",
                "PySide6/plugins/imageformats/qsvg.dll",
                "PySide6/plugins/styles/qmodernwindowsstyle.dll",
            )
        ):
            return True
        return len(path.parts) == 2 and (path.name in qt_keep or path.suffix == ".py")
    if name.startswith("shiboken6/") and name.lower().endswith(".dll"):
        return path.name.startswith("shiboken6.")
    if name.startswith("cv2/opencv_videoio_ffmpeg"):
        return False
    if ".dist-info/" in name or name.startswith("docx/templates/"):
        return True
    if any(part in ("test", "tests", "__pycache__", "samples", "examples") for part in path.parts[:-1]):
        return False
    return not name.endswith((".pdb", ".pyc", ".h", ".cpp", ".hpp", ".pyi", ".c", ".pxd", ".pyx", ".exe"))


def extract(z, info, folder, name):
    p = PurePosixPath(name)
    assert not p.is_absolute() and ".." not in p.parts and "\\" not in name and ":" not in name
    dst = folder.joinpath(*p.parts)
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        if dst.read_bytes() != z.read(info):
            raise RuntimeError("Duplicate wheel path " + name)
        return
    with z.open(info) as inp, dst.open("wb") as out:
        shutil.copyfileobj(inp, out)


def assemble(d):
    lib = d / "runtime"
    pkg = lib / "packages"
    assets = d / "app"
    tools = d / "tools"
    models = d / "models"
    lic = d / "licenses"
    for folder in [lib, pkg, assets, tools, models, lic]:
        folder.mkdir(exist_ok=True, parents=True)
    with zipfile.ZipFile(CACHE / PYTHON) as z:
        for f in z.infolist():
            if not f.is_dir():
                extract(z, f, lib, f.filename)
    (lib / "python314._pth").write_text("python314.zip\n.\npackages\n../app\n", encoding="ascii")
    shutil.copyfile(lib / "LICENSE.txt", lic / "CPython.txt")
    for r in wheels():
        if r["name"].lower() == "pefile":
            continue
        with zipfile.ZipFile(CACHE / r["file"]) as z:
            for f in z.infolist():
                if f.is_dir():
                    continue
                name = re.sub(r"^[^/]+\.data/(purelib|platlib)/", "", f.filename)
                if r["file"].startswith("rapidocr_"):
                    if "PP-OCRv4" in name and name.endswith(".onnx"):
                        extract(z, f, models, Path(name).name)
                    continue
                if keep(name):
                    extract(z, f, pkg, name)
    for n in MODELS:
        shutil.copyfile(CACHE / n, models / n)
    shutil.copyfile(CACHE / "NotoSansSC.ttf", assets / "NotoSansSC.ttf")
    for n in NOTICES:
        shutil.copyfile(CACHE / n, lic / n)
    for n in ["native.lock.json", "wheels.lock.json"]:
        shutil.copyfile(WD / "build" / n, lic / n)
    for p in (NATIVE / "bin").iterdir():
        if p.name in (
            "ffmpeg.exe",
            "ffprobe.exe",
            "RiceSpeech.exe",
            "libc++.dll",
            "libunwind.dll",
            "libwinpthread-1.dll",
        ) or re.fullmatch(r"(avcodec|avformat|avfilter|avutil|swresample|swscale)-\d+\.dll", p.name):
            shutil.copyfile(p, tools / p.name)
    shutil.copytree(NATIVE / "licenses", lic / "media")
    shutil.copyfile(NATIVE / "RiceClick.exe", d / "RiceClick.exe")
    shutil.copyfile(ROOT / "LICENSE", lic / "RiceClick-MIT.txt")
    for path in (ROOT / "src").iterdir():
        if path.suffix in (".json", ".py"):
            shutil.copyfile(path, assets / path.name)
    for path in (WD / "app").iterdir():
        if path.suffix in (".json", ".py", ".qss", ".svg"):
            shutil.copyfile(path, assets / path.name)
    (assets / "assets").mkdir()
    shutil.copyfile(ROOT / "src/assets/Mascot.png", assets / "assets/Mascot.png")
    shutil.copyfile(WD / "build/RiceClick.ico", assets / "assets/RiceClick.ico")
    for f in (ROOT / "examples").glob("*.riceclick"):
        extract_target = assets / "examples" / f.name
        extract_target.parent.mkdir(exist_ok=True)
        shutil.copyfile(f, extract_target)
    for name, dest in [("README.md", "Read Me - 使用说明.txt"), ("THIRD_PARTY.md", "licenses/README.txt")]:
        p = WD / name
        if not p.is_file():
            raise FileNotFoundError(name)
        (d / dest).write_text(p.read_text("utf-8"), encoding="utf-8-sig")
    for p in d.rglob("*"):
        if p.name == ".DS_Store":
            p.unlink()
        if p.is_symlink():
            raise ValueError("Disallowed link " + p.name)
    for filename in ("rice_main.py", "check.svg", "chevron.svg", "NotoSansSC.ttf", "assets/Mascot.png"):
        if not (assets / filename).is_file():
            raise FileNotFoundError(filename)
    record_manifest(d)


def record_manifest(folder):
    entries = []
    for p in sorted(folder.rglob("*")):
        if not p.is_file():
            continue
        path = p.relative_to(folder).as_posix()
        if p.suffix.lower() in (".pyc", ".key", ".pfx", ".p8", ".pem", ".p12") or p.name in (
            "shellproof.exe",
            "settings.json",
            ".env",
            "environment.json",
            ".DS_Store",
        ):
            raise ValueError("Unwanted file: " + path)
        entries.append(digest(p) + "  " + path)
    (BUILD / "package-manifest.txt").write_text("\n".join(entries) + "\n", encoding="utf-8", newline="\n")


def package():
    BUILD.mkdir(parents=True, exist_ok=True)
    fetch_all(wheels() + [PINS[f] for f in [PYTHON, "NotoSansSC.ttf", *NOTICES, *MODELS]])
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        stage = Path(tmp) / TITLE
        assemble(stage)
        if APP.exists():
            if not (APP / "RiceClick.exe").is_file() or APP.is_symlink():
                raise RuntimeError("Unexpected app directory")
            APP.rename(Path(tmp) / "old")
        stage.rename(APP)
    print("Staged", sum(p.is_file() for p in APP.rglob("*")), "files")


def archive():
    out = ROOT / "dist" / ("RiceClick-" + VERSION)
    out.mkdir(parents=True, exist_ok=True)
    result = out / f"RiceClick-{VERSION}-Windows-x64.zip"
    expected = {
        s.split("  ", 1)[1]: s[:64] for s in (BUILD / "package-manifest.txt").read_text("utf-8").splitlines()
    }
    for name in ("RiceClick.exe", "app/check.svg", "app/chevron.svg", "app/rice_main.py"):
        if name not in expected:
            raise RuntimeError("Incomplete package")
    with zipfile.ZipFile(result, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for name, sha in expected.items():
            p = APP / name
            if not p.is_file() or p.is_symlink() or digest(p) != sha:
                raise RuntimeError("Changed after staging: " + name)
            z.write(p, TITLE + "/" + name)
    with zipfile.ZipFile(result, "r") as z:
        if len(z.namelist()) != len(expected) or z.testzip() is not None:
            raise RuntimeError("Bad Windows ZIP")
    checksum = digest(result)
    result.with_suffix(".sha256").write_text(checksum + "\n", encoding="ascii")
    print(result.name, result.stat().st_size, checksum)


if __name__ == "__main__":
    if "--archive-only" not in sys.argv:
        package()
    if "--archive-only" in sys.argv or "--zip" in sys.argv:
        archive()
