"""Read memory counters for our own Windows build with isolated example data."""

import ctypes as c
import hashlib
import json
import os
import platform
import statistics
import subprocess
import tempfile
import time
import urllib.request
import zipfile
from ctypes import wintypes as w
from pathlib import Path

MIB = 1024 * 1024
ROOT = Path(__file__).resolve().parents[2]
NAME = "RiceClick-1.1.0-Windows-x64.zip"
EXPECTED = "f468c649c72af1ae1caf2bd8df565174922fdc505e24da09700da7ec4e7b160d"
LINK = "https://github.com/SupeR1cee/RiceClick/releases/download/v1.1.0/" + NAME


class Counters(c.Structure):
    _fields_ = [
        ("cb", w.DWORD),
        ("faults", w.DWORD),
        ("peak", c.c_size_t),
        ("working", c.c_size_t),
        ("peak_paged", c.c_size_t),
        ("paged", c.c_size_t),
        ("peak_nonpaged", c.c_size_t),
        ("nonpaged", c.c_size_t),
        ("pagefile", c.c_size_t),
        ("peak_pagefile", c.c_size_t),
        ("commit", c.c_size_t),
        ("private", c.c_size_t),
        ("shared_commit", c.c_uint64),
    ]


def counters(proc):
    api = c.windll.psapi.GetProcessMemoryInfo
    api.argtypes = (w.HANDLE, c.POINTER(Counters), w.DWORD)
    api.restype = w.BOOL
    info = Counters()
    for length in (c.sizeof(info), Counters.private.offset):
        info.cb = length
        if api(int(proc._handle), c.byref(info), length):
            return tuple(round(getattr(info, k) / MIB, 2) for k in ("working", "private", "peak", "commit"))
    raise c.WinError()


def own_window(proc, popup):
    api = c.windll.user32
    api.GetWindowThreadProcessId.argtypes = [w.HWND, c.POINTER(w.DWORD)]
    api.IsWindowVisible.argtypes = [w.HWND]
    api.GetWindowTextW.argtypes = (w.HWND, w.LPWSTR, c.c_int)
    matches = []
    callback = c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)

    @callback
    def inspect(window, extra):
        pid = w.DWORD()
        api.GetWindowThreadProcessId(window, c.byref(pid))
        if pid.value == proc.pid and api.IsWindowVisible(window):
            title = c.create_unicode_buffer(260)
            api.GetWindowTextW(window, title, len(title))
            if title.value.startswith("RiceClick") and (
                "PNG" in title.value if popup else "米粒右键" in title.value
            ):
                matches.append(window)
        return True

    api.EnumWindows.argtypes = (callback, w.LPARAM)
    api.EnumWindows(inspect, 0)
    return matches[0] if matches else None


def measure_ui(app, env, selection=None):
    cmd = [app / "RiceClick.exe"]
    if selection:
        cmd.extend(["--explorer", str(selection)])
    with subprocess.Popen(cmd, cwd=app, env=env) as process:
        wnd = None
        try:
            deadline = time.monotonic() + 25
            while process.poll() is None and time.monotonic() < deadline:
                wnd = own_window(process, selection is not None)
                if wnd:
                    break
                time.sleep(0.1)
            if not wnd:
                raise RuntimeError("Expected RiceClick window did not open")
            time.sleep(2)
            values = []
            for _ in range(41):
                assert process.poll() is None
                values.append(counters(process))
                time.sleep(0.1)
            assert own_window(process, selection is not None) == wnd
            rows = list(zip(*values))
            return [
                statistics.median(rows[0]),
                statistics.median(rows[1]),
                max(rows[2]),
                statistics.median(rows[3]),
            ]
        finally:
            if wnd and process.poll() is None:
                c.windll.user32.PostMessageW(w.HWND(wnd), 0x0010, 0, 0)
            try:
                process.wait(timeout=6)
            except subprocess.TimeoutExpired:
                process.terminate()
                process.wait(timeout=6)


def worker(app, env, request):
    cmd = [app / "runtime/python.exe", "-I", "-X", "utf8", "-B", "-m", "rcworker"]
    with subprocess.Popen(
        cmd, env=env, cwd=app / "app", stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE
    ) as proc:
        out, err = proc.communicate(json.dumps(request).encode() + b"\n", timeout=75)
        assert proc.returncode == 0 and out, err[-160:]
        body = json.loads(out)
        assert not body.get("error")
        return body, counters(proc)[2]


def profile():
    if platform.system() != "Windows" or c.sizeof(c.c_void_p) != 8:
        raise SystemExit("Use 64-bit Python on Windows x64")
    with tempfile.TemporaryDirectory(prefix="RiceClick-size-") as tmp:
        folder = Path(tmp)
        archive = ROOT / ".work/measured" / NAME
        if not archive.is_file():
            archive = folder / NAME
            urllib.request.urlretrieve(LINK, archive)
        with archive.open("rb") as source:
            if hashlib.file_digest(source, "sha256").hexdigest() != EXPECTED:
                raise ValueError("Release ZIP digest mismatch")
        with zipfile.ZipFile(archive) as z:
            expanded = sum(i.file_size for i in z.infolist())
            z.extractall(folder)
        app = folder / "RiceClick"
        config = folder / "data/RiceClick"
        config.mkdir(parents=True)
        (config / "settings.json").write_text('{"language":"zh"}', encoding="utf-8")
        env = dict(os.environ, LOCALAPPDATA=str(config.parent))
        sample = folder / "sample.png"
        sample.write_bytes((app / "app/assets/Mascot.png").read_bytes())
        report = [
            "## RiceClick 1.1.0 · Windows x64 memory",
            f"**{platform.platform()}**. ZIP {archive.stat().st_size:,} bytes. Unpacked {expanded:,} bytes.",
            f"Tested ZIP SHA-256: `{EXPECTED}`",
            "",
            "Medians of 41 samples per session, 100 ms apart, starting two seconds after the requested window appeared. Peak is measured from process start, including shared pages. Private WS excludes shared pages. Commit is a separate counter.",
            "",
            "| Window | Run | WS (MiB) | Private WS (MiB) | Peak WS (MiB) | Commit (MiB) |",
            "|---|---:|---:|---:|---:|---:|",
        ]
        for title, file in [("Home", None), ("PNG menu", sample)]:
            for j in range(3):
                data = measure_ui(app, env, file)
                line = f"| {title} | {j + 1} | " + " | ".join(f"{n:.2f}" for n in data) + " |"
                print(line, flush=True)
                report.append(line)
        req = dict(mode="preview", lang="zh", paths=[str(sample)], steps=[dict(op="compress", arg="500")])
        pre, first = worker(app, env, req)
        result, second = worker(app, env, dict(req, mode="run", parent=str(folder), sig=pre["sig"]))
        assert result["generated"] >= 1 and result["issues"] == 0
        assert sample.read_bytes() == (app / "app/assets/Mascot.png").read_bytes()
        assert next(Path(result["out"]).iterdir()).stat().st_size <= 500 * 1024
        report.extend(
            [
                "",
                f"Separate worker peak working sets for the bundled PNG → 500 KB. Plan: **{first:.2f} MiB**. Compression: **{second:.2f} MiB**. These are worker-only values.",
            ]
        )
        print(report[-1], flush=True)
        if os.getenv("GITHUB_STEP_SUMMARY"):
            with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf-8") as log:
                log.write("\n".join(report) + "\n")


if __name__ == "__main__":
    profile()
