#!/usr/bin/env python3
"""Create an isolated Universal 2 runtime from a PSF signed archive and pinned wheels.
Only expand the installer. Do not invoke installation scripts or change system Python.
"""

import concurrent.futures
import hashlib
import json
import os
import shutil
import subprocess as sp
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
work = ROOT / ".work"
downloads = work / "downloads"
downloads.mkdir(exist_ok=True, parents=True)


def cmd(*args):
    return sp.check_output([str(a) for a in args], text=True, stderr=sp.STDOUT)


def fetch(item):
    path = downloads / item["file"]
    if not path.exists():
        print("Downloading", path.name, flush=True)
        part = path.with_suffix(path.suffix + ".part")
        cmd(
            "curl",
            "--proto",
            "=https",
            "--proto-redir",
            "=https",
            "--fail",
            "-LsS",
            "--retry",
            "3",
            item["url"],
            "-o",
            part,
        )
        part.rename(path)
    if hashlib.sha256(path.read_bytes()).hexdigest() != item["sha256"]:
        raise ValueError("Bad digest: " + str(path))
    return path


def install():
    pkg = fetch(
        dict(
            file="python.pkg",
            url="https://www.python.org/ftp/python/3.14.10/python-3.14.10-macos11.pkg",
            sha256="286c7018aa2730f6747ca433dccdc2b31be45f078a9ea0ffa44d5f06368fd2d7",
        )
    )
    if "Python Software Foundation" not in cmd("pkgutil", "--check-signature", pkg):
        raise ValueError("Missing PSF signature")
    wheelList = json.loads(Path("scripts/wheels.lock.json").read_text())
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        list(pool.map(fetch, wheelList))
    pkgroot = work / "build/pkg"
    if not pkgroot.exists():
        pkgroot.parent.mkdir(exist_ok=True, parents=True)
        cmd("pkgutil", "--expand-full", pkg, pkgroot)
    src = pkgroot / "Python_Framework.pkg/Payload/Versions/3.14"
    py = src / "lib/python3.14"
    runtime = work / "python"
    if runtime.exists():
        shutil.rmtree(runtime)
    fw = runtime / "Frameworks"
    rs = runtime / "Resources"
    vendor = rs / "vendor"
    notices = rs / "licenses"
    for folder in (fw, vendor, notices, runtime / "MacOS"):
        folder.mkdir(parents=True, exist_ok=True)
    for p in py.iterdir():
        if p.name.startswith(("_sysconfigdata", "_sysconfig_vars", "config-")):
            continue
        if p.name in (
            "turtledemo",
            "unittest",
            "tkinter",
            "venv",
            "site-packages",
            "lib-dynload",
            "ensurepip",
            "idlelib",
            "test",
            "__pycache__",
            "pydoc_data",
            "turtle.py",
            "_pyrepl",
        ):
            continue
        if p.is_dir():
            shutil.copytree(
                p,
                rs / "stdlib" / p.name,
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "test", "tests"),
            )
        elif p.suffix in (".py", ".txt"):
            (rs / "stdlib").mkdir(exist_ok=True)
            shutil.copyfile(p, rs / "stdlib" / p.name)
    shutil.copyfile(py / "LICENSE.txt", notices / "Python-3.14.10.txt")
    core = fw / "libRicePython.dylib"
    shutil.copyfile(src / "Python", core)
    for p in (py / "lib-dynload").glob("*.so"):
        if p.name.startswith(
            (
                "_test",
                "xx",
                "_xx",
                "_tk",
                "_curses",
                "_hashlib",
                "_ssl",
                "_zstd",
                "_remote_debugging",
                "_ctypes_test",
                "readline",
            )
        ):
            continue
        shutil.copyfile(p, fw / p.name)
    # .so extension modules are kept in Frameworks. Symlinks let Python packages
    # find their own extensions without adding writable directories to sys.path.
    extras = {}
    for w in wheelList:
        with zipfile.ZipFile(downloads / w["file"]) as z:
            for entry in z.infolist():
                name = entry.filename
                if (
                    entry.is_dir()
                    or "/__pycache__/" in name
                    or name.endswith((".pyc", ".pyo", ".pyx", ".pxd", ".pxi", ".c", ".h", ".hpp"))
                ):
                    continue
                if ".." in Path(name).parts or name.startswith("/"):
                    raise ValueError(name)
                if name.endswith((".so", ".dylib")):
                    if "/_imagingtk." in name:
                        continue
                    extras.setdefault(name, []).append((w["file"], z.read(entry)))
                else:
                    target = vendor / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(z.read(entry))
                    if target.name.upper().startswith(("LICENSE", "LICENCE", "COPYING", "NOTICE", "AUTHORS")):
                        shutil.copyfile(target, notices / (w["name"] + "-" + target.name))
    tmp = work / "build"
    for key, items in extras.items():
        target = fw / Path(key).name
        target.parent.mkdir(exist_ok=True)
        if target.exists():
            raise ValueError("Library collision " + str(target))
        if len(items) == 1:
            target.write_bytes(items[0][1])
        else:
            libs = []
            for ix, (name, data) in enumerate(items):
                f = tmp / ("arch" + str(ix))
                f.write_bytes(data)
                libs.append(f)
            cmd("lipo", "-create", *libs, "-output", target)
        if target.suffix == ".so":
            link = vendor / key
            link.parent.mkdir(parents=True, exist_ok=True)
            link.symlink_to(os.path.relpath(target, link.parent))

    def fix(f):
        f.chmod(0o755)
        cmd("lipo", f, "-verify_arch", "arm64", "x86_64")
        deps = set(
            line.strip().split(" (compatibility")[0]
            for line in cmd("otool", "-L", f).splitlines()
            if line.startswith("\t")
        )
        args = []
        if f.suffix == ".dylib":
            args += ["-id", "@rpath/" + f.name]
        for dep in deps:
            if dep.startswith(("/usr/lib/", "/System/Library/")):
                continue
            if dep.endswith("/" + f.name) or dep == f.name or (f == core and dep.endswith("/Python")):
                continue
            filename = Path(dep).name
            if not (fw / filename).exists():
                raise ValueError("Missing dependency " + str(f) + " → " + dep)
            if dep != "@executable_path/../Frameworks/" + filename:
                # Keep Python module and its dependencies independent of symlink layout.
                args.extend(["-change", dep, "@rpath/" + filename])
        if args:
            cmd("install_name_tool", *args, f)
        cmd("codesign", "--force", "-s", "-", f)

    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        list(pool.map(fix, [f for f in fw.rglob("*") if f.is_file()]))
    exe = runtime / "MacOS" / "RiceEngine"
    cmd(
        "clang",
        "-Os",
        "-mmacosx-version-min=14.0",
        "-arch",
        "arm64",
        "-arch",
        "x86_64",
        "-I" + str(src / "include/python3.14"),
        "src/runner.c",
        core,
        "-Wl,-rpath,@executable_path/../Frameworks",
        "-o",
        exe,
    )
    cmd("codesign", "--force", "-s", "-", exe)
    (rs / "engine.py").write_text(
        "import json,sys,docx,openpyxl,pypdf,qrcode,hashlib,subprocess,platform; from PIL import Image,ImageFont,features; print(sys.version,platform.machine(),features.check('webp'),hashlib.sha256(b'').hexdigest()[:6])"
    )
    print(cmd(exe))
    (rs / "engine.py").unlink()


if __name__ == "__main__":
    try:
        install()
    except sp.CalledProcessError as e:
        print(e.output, file=sys.stderr)
        raise
