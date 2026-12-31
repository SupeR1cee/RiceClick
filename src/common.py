"""Trusted paths, process lifecycle, validation and local file selection."""

import hashlib
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import threading
import unicodedata
from collections import Counter
from pathlib import Path

from catalog import DOC, IMAGE, SPECS, TYPES

HERE = Path(__file__).resolve().parent
PORTABLE = os.name == "nt" or os.environ.get("RICE_TEST_WINDOWS_BACKEND") == "yes"
BIN = HERE.parent / ("tools" if PORTABLE else "MacOS")
cancel_event = threading.Event()


def check_cancel():
    if cancel_event.is_set():
        raise Cancelled()


def link_like(p):
    if p.is_symlink():
        return True
    if os.name == "nt" and p.exists():
        return bool(getattr(p.lstat(), "st_file_attributes", 0) & 0x400)
    return False


def invalid_windows_name(name):
    # Windows recognizes DOS device names even when they have an extension.
    head = str(name).partition(".")[0].rstrip(" ").upper()
    return (
        not name
        or name in (".", "..")
        or name[-1] in ". "
        or bool(re.search(r'[\x00-\x1f/\\:*?"<>|]', name))
        or head in {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$"}
        or bool(re.fullmatch(r"(?:COM|LPT)[0-9¹²³]", head))
    )


def allow_root(p):
    if not PORTABLE:
        return
    if os.name == "nt":
        if not re.fullmatch(r"[A-Za-z]:", p.drive):
            fail("请先复制到本地磁盘。", "Select a local drive.")
        if any(invalid_windows_name(part) for part in p.parts[1:]):
            fail("路径中有 Windows 不支持的名称", "Invalid Windows path")
        if any(link_like(d) for d in (p, *p.parents)):
            fail("不处理链接或联接目录", "Links and junctions are skipped")
    elif not p.is_absolute() or p.is_symlink():
        fail("请选择本地路径", "Choose a local path")


SERVICES = json.loads((HERE / "music.json").read_text())
SPECIAL = {x: k for k, arr in SERVICES.items() for x in arr}
MAX_FILES = 5000
MAX_PAGES = 500
OUTPUT_EXTENSIONS = set(
    TYPES["media"] + IMAGE + DOC + ["zip", "srt", "xml", "rtf", "dat", "text", "jpeg", "avif"]
)
SKIP_PACKAGES = (
    "app",
    "pkg",
    "photoslibrary",
    "bundle",
    "framework",
    "pages",
    "numbers",
    "key",
    "xcodeproj",
    "rtfd",
    "workflow",
    "xcworkspace",
)
AUDIO_REQUIRED = ("mp3", "m4a", "wav", "flac", "norm", "denoise", "aparam", "stems", "silence", "srt")
lang = "zh"


def tr(zh, en):
    return en if lang == "en" else zh


def configure(config):
    global lang
    lang = "en" if config.get("lang") == "en" else "zh"


def fail(zh, en):
    raise ValueError(tr(zh, en))


def toolname(k):
    return SPECS[k][lang]


def ext(p):
    return p.suffix.lstrip(".").lower()


def pos(n):
    return str(n).zfill(3)


def same(p):
    return unicodedata.normalize("NFC", str(p)).casefold()


def clean(name, default="file"):
    name = re.sub(r'[\x00-\x1f\x7f/\\:*?"<>|\u202a-\u202e\u2066-\u2069]', "_", str(name)).strip(" .")
    result = name.encode("utf8")[:190].decode("utf8", "ignore").rstrip(" .") or default
    if PORTABLE and result and invalid_windows_name(result):
        result = "_" + result
    return result


def natural(p):
    return [int(x) if x.isdecimal() else x for x in re.split(r"(\d+)", same(p))]


def number(a, low, high, decimal=False):
    if not re.fullmatch(r"-?\d{1,10}(?:\.\d{1,4})?" if decimal else r"-?\d{1,10}", str(a)):
        fail(f"需要一个 {low} 至 {high} 之间的数值", f"Enter a number from {low} to {high}")
    n = float(a) if decimal else int(a)
    if not low <= n <= high:
        fail(f"参数范围为 {low}–{high}", f"Value must be {low}–{high}")
    return n


def parts(s, n):
    items = [x.strip() for x in s.replace("｜", "|").split("|")]
    if len(items) != n:
        fail(f"请用 | 分隔 {n} 个参数", f"Expected {n} values separated by |")
    return items


def dims(a, even=False):
    w, h = parts(re.sub(r"[xX×*]", "|", a), 2)
    w, h = number(w, 16, 12000), number(h, 16, 12000)
    if w * h > 52000000 or (even and (w % 2 or h % 2 or w > 8192 or h > 8192)):
        fail("尺寸过大，或视频宽高不是偶数", "Excessive dimensions or odd video dimensions")
    return w, h


def color(v):
    if not re.fullmatch(r"#[\da-fA-F]{6}", v):
        fail("请输入 #RRGGBB 颜色值", "Use a #RRGGBB color")
    return v


def fmt_size(n):
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if n < 1024 or unit == "TB":
            return (str(int(n)) if unit == "B" else f"{n:.1f}") + " " + unit
        n /= 1024


def uniq(p):
    if not os.path.lexists(p):
        return p
    for i in range(2, 50001):
        t = p.with_name(p.stem + "-" + str(i) + p.suffix)
        if not os.path.lexists(t):
            return t
    fail("同名文件过多", "Too many filename conflicts")


def progress(index, count, detail):
    check_cancel()
    msg = json.dumps({"done": index, "total": max(count, 1), "detail": str(detail)[:250]}, ensure_ascii=False)
    print("RICE:" + msg, file=sys.stderr, flush=True)


class Cancelled(BaseException):
    pass


def cancelled(*_):
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
    raise Cancelled()


def cmd(args, timeout=180, stderr=False, watch=None):
    # Keep output bounded while reporting timecodes from long local media jobs.
    if PORTABLE:
        from win_backend import run_local

        return run_local(args, timeout, stderr, watch)
    if watch:
        import threading

        with tempfile.TemporaryFile() as errors:
            with subprocess.Popen(
                [str(v) for v in args],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=errors,
                start_new_session=True,
            ) as p:

                def read():
                    for line in p.stdout:
                        watch(line)

                monitor = threading.Thread(target=read, daemon=True)
                try:
                    monitor.start()
                    p.wait(timeout=timeout)
                except BaseException:
                    if p.poll() is None:
                        try:
                            os.killpg(p.pid, signal.SIGKILL)
                        except ProcessLookupError:
                            pass
                        p.wait()
                    raise
                finally:
                    monitor.join(timeout=1)
                if p.returncode:
                    errors.seek(max(0, errors.tell() - 420))
                    raise ValueError(
                        errors.read().decode(errors="replace").strip()
                        or tr("媒体处理失败", "Media processing failed")
                    )
                return b""

    # Only helpers in this bundle and Apple tools requested by our own operations.
    with subprocess.Popen(
        [str(v) for v in args],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        start_new_session=True,
    ) as p:
        try:
            out, err = p.communicate(timeout=timeout)
        except BaseException:
            if p.poll() is None:
                try:
                    os.killpg(p.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                p.wait()
            raise
        if p.returncode:
            hint = err.decode(errors="replace").strip()[-360:]
            raise ValueError(
                hint
                or tr(
                    "本机组件无法处理，请检查文件是否完整和格式是否可读。",
                    "Local processing failed. Check the file and its format.",
                )
            )
        return err if stderr else out


def binary(name):
    if PORTABLE:
        from win_backend import tool_path

        return tool_path(name)
    exe = BIN / name
    if exe.is_file():
        return exe
    if HERE.name == "src":
        for loc in ("media/bin", "speech", "dev"):
            local = HERE.parent / ".work" / loc / name
            if local.is_file():
                return local
    fail("缺少组件 " + name, "Missing component: " + name)


def native(p, mode, *extra, timeout=150):
    if PORTABLE:
        from win_backend import native_op

        return native_op(p, mode, *extra)
    return json.loads(cmd([binary("RiceVision"), mode, p, *extra], timeout))


def scheme(p):
    if ext(p) in SPECIAL:
        return "protected"
    for k in ["image", "video", "audio", "table", "pdf", "doc", "zip"]:
        if ext(p) in TYPES[k]:
            return k
    return "other"


def inside_path(v):
    p = Path(v)
    allow_root(p)
    if not p.is_absolute() or p.is_symlink() or ".." in p.parts or not p.exists():
        fail("请重选原件，暂不读取符号链接。", "Select the originals. Symbolic links are skipped.")
    return p


class Selection:
    def __init__(self, values, aux=None):
        if not isinstance(values, list) or not values:
            fail("请选择文件或文件夹。", "Select files or folders.")
        self.roots = []
        self.files = []
        self.rel = {}
        self.dirs = []
        self.empty = []
        seen = set()
        self.total = 0
        self.fingerprint = hashlib.sha256()
        names = set()

        def remember(p):
            st = p.stat()
            self.fingerprint.update(
                repr((str(p), st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns)).encode()
            )
            return st

        def add(p, rel):
            if link_like(p) or not p.is_file() or p in seen:
                return
            seen.add(p)
            self.rel[p] = rel
            self.files.append(p)
            self.total += remember(p).st_size
            if len(self.files) > MAX_FILES:
                fail("超过 5000 个文件，请分批。", "Select up to 5,000 files per batch.")
            if len(self.files) % 250 == 0:
                progress(0, 1, tr("扫描文件", "Scanning") + " · " + str(len(self.files)))

        inputs = sorted([inside_path(p) for p in values], key=natural)
        for path in inputs:
            if path in self.roots:
                continue
            self.roots.append(path)
            top = path.name
            seq = 1
            while same(top) in names:
                seq += 1
                top = path.stem + "-" + str(seq) + path.suffix
            names.add(same(top))
            if path.is_file():
                add(path, Path(top))
                continue
            if not path.is_dir() or ext(path) in SKIP_PACKAGES:
                fail("请选择普通文件夹", "Choose a regular folder")
            prefix = Path(top) if len(inputs) > 1 else Path()

            def abort(ex):
                raise ex

            for root, dirs, files in os.walk(path, followlinks=False, onerror=abort):
                folder = Path(root)
                if link_like(folder):
                    dirs.clear()
                    continue
                relative = prefix / folder.relative_to(path)
                self.dirs.append((folder, relative))
                remember(folder)
                if len(self.dirs) > 10000:
                    fail("目录过多，请分批。", "Too many folders. Try a smaller selection.")
                if not dirs and not [f for f in files if f != ".DS_Store"]:
                    self.empty.append(relative)
                dirs[:] = sorted(
                    [
                        n
                        for n in dirs
                        if not n.startswith((".", "RiceBox-", "RiceClick-"))
                        and ext(Path(n)) not in SKIP_PACKAGES
                        and not link_like(folder / n)
                    ],
                    key=natural,
                )
                for f in sorted(files, key=natural):
                    if not f.startswith("."):
                        add(folder / f, relative / f)
        self.logo = None
        if aux:
            self.logo = inside_path(aux)
            if not self.logo.is_file() or ext(self.logo) not in IMAGE:
                fail("请指定水印图片", "Choose a watermark image")
            remember(self.logo)

    @property
    def sig(self):
        return self.fingerprint.hexdigest()

    def summary(self):
        return dict(
            count=len(self.files),
            size=self.total,
            sizeLabel=fmt_size(self.total),
            folders=len(self.dirs),
            formats=dict(
                Counter(ext(p) if scheme(p) != "other" else "other" for p in self.files).most_common(45)
            ),
            filenames=[str(self.rel[p]) for p in self.files[:10]],
            sig=self.sig,
        )
