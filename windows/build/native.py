"""Cross-compile the Windows app launcher, sound helpers and media libraries."""

import json
import os
import platform
import shutil
import subprocess as sp
import tarfile
import tempfile
from pathlib import Path

from download import CACHE, ROOT, WD, fetch_all

LOCK = json.loads((WD / "build/native.lock.json").read_text("utf-8"))
ITEMS = {it["file"]: it for it in LOCK}
OUT = ROOT / ".work/native"
CORE = [
    "lame-3.100.tar.gz",
    "ffmpeg-8.1.4.tar.xz",
    "zlib.tar.gz",
    "openh264.tar.gz",
    "whisper.cpp-1.9.6.tar.gz",
    "Whisper.LICENSE",
]


def compiler():
    suffix = {"Darwin": "macos-universal", "Linux": "ubuntu-22.04-x86_64"}[platform.system()]
    archive = next(i for i in LOCK if i["file"].endswith(suffix + ".tar.xz"))
    folder = ROOT / ".work" / archive["file"][:-7]
    if not (folder / "bin/x86_64-w64-mingw32-clang").is_file():
        fetch_all([archive])
        with tarfile.open(CACHE / archive["file"]) as tf:
            tf.extractall(ROOT / ".work", filter="data")
    return folder


def launcher(tool):
    OUT.mkdir(exist_ok=True, parents=True)
    b = WD / "build"
    sp.run(
        [tool / "bin/x86_64-w64-mingw32-windres", "-i", "launcher.rc", "-o", OUT / "icon.o"],
        cwd=b,
        check=True,
    )
    sp.run(
        [
            tool / "bin/x86_64-w64-mingw32-clang",
            "-Os",
            "-s",
            "-municode",
            "-mwindows",
            "-static",
            "launcher.c",
            OUT / "icon.o",
            "-lshell32",
            "-o",
            OUT / "RiceClick.exe",
        ],
        cwd=b,
        check=True,
    )
    for lib in ("libc++.dll", "libunwind.dll", "libwinpthread-1.dll"):
        (OUT / "bin").mkdir(exist_ok=True)
        shutil.copyfile(tool / "x86_64-w64-mingw32/bin" / lib, OUT / "bin" / lib)
    (OUT / "licenses").mkdir(exist_ok=True)
    shutil.copyfile(tool / "LICENSE.TXT", OUT / "licenses/llvm-mingw.txt")


def build():
    fetch_all([ITEMS[k] for k in CORE])
    tool = compiler()
    launcher(tool)
    sp.run(
        [
            tool / "bin/x86_64-w64-mingw32-clang",
            "-Os",
            "-s",
            "-municode",
            WD / "tests/shellproof.c",
            "-o",
            OUT / "shellproof.exe",
            "-lole32",
            "-lshell32",
            "-luuid",
            "-luser32",
            "-lgdi32",
        ],
        check=True,
    )
    with tempfile.TemporaryDirectory(prefix="rice-w64-", dir="/tmp") as tmp:
        work = Path(tmp)
        (work / "llvm").symlink_to(tool, target_is_directory=True)
        env = dict(
            os.environ,
            BUILD_DIR=str(work),
            CACHE=str(CACHE),
            OUT=str(OUT),
            PATH=str(work / "llvm/bin") + os.pathsep + os.environ["PATH"],
        )
        for kind in ["speech", "media"]:
            log = ROOT / ".work" / ("compile-" + kind + ".log")
            print("Compiling " + kind, flush=True)
            with log.open("w") as f:
                result = sp.run(["bash", WD / "build" / (kind + ".sh")], env=env, stdout=f, stderr=sp.STDOUT)
            if result.returncode:
                print("\n".join(x[:300] for x in log.read_text(errors="replace").splitlines()[-36:]))
                if (work / "ffmpeg-8.1.4/ffbuild/config.log").is_file():
                    print((work / "ffmpeg-8.1.4/ffbuild/config.log").read_text(errors="replace")[-1350:])
                raise SystemExit(result.returncode)
    for p in (OUT / "bin").glob("*.dll"):
        if p.stem in ("avcodec", "avformat", "avutil", "avfilter", "swresample", "swscale"):
            p.unlink()
    print("Cross-build complete.")


if __name__ == "__main__":
    build()
