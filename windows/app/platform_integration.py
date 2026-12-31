"""Optional Explorer verbs and per-user settings. Never change Windows security policy."""

import ctypes
import hashlib
import json
import os
import tempfile
from ctypes import wintypes
from pathlib import Path

from design import DEV, HERE

WINDOWS = os.name == "nt"
BASE = HERE.parent
EXE = BASE / "RiceClick.exe"
SECTIONS = (("*", "%1"), ("Directory", "%1"), (r"Directory\Background", "%V"))
ROOTS = [(rf"Software\Classes\{k}\shell\RiceClick.FileTools", arg) for k, arg in SECTIONS]


def config_dir():
    if WINDOWS:
        return Path(os.environ["LOCALAPPDATA"]) / "RiceClick"
    return Path.home() / "Library" / "Application Support" / "RiceClick-Windows-Preview"


def private_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
        tmp = Path(out.name)
        out.write(data)
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


class Settings(dict):
    def __init__(self, base=None, lang=None):
        super().__init__()
        self.base = base or config_dir()
        self.path = self.base / "settings.json"
        if self.path.is_file():
            try:
                existing = json.loads(self.path.read_text("utf-8"))
                if isinstance(existing, dict):
                    self.update(existing)
            except (ValueError, OSError):
                pass
        self.setdefault("language", lang or "zh")

    def save(self):
        private_write(self.path, json.dumps(self, indent=2, ensure_ascii=False).encode("utf-8"))


class Blob(ctypes.Structure):
    _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_ubyte))]


def protect(blob, decrypt=False):
    if not WINDOWS:
        raise RuntimeError("Windows user protection is unavailable in the Mac preview")
    api = ctypes.WinDLL("crypt32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    func = api.CryptUnprotectData if decrypt else api.CryptProtectData
    func.restype = wintypes.BOOL
    func.argtypes = [
        ctypes.POINTER(Blob),
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.c_void_p,
        wintypes.DWORD,
        ctypes.POINTER(Blob),
    ]
    buf = (ctypes.c_ubyte * len(blob)).from_buffer_copy(blob)
    src = Blob(len(blob), buf)
    dst = Blob()
    if not func(ctypes.byref(src), None, None, None, None, 1, ctypes.byref(dst)):
        raise ctypes.WinError(ctypes.get_last_error())
    kernel.LocalFree.argtypes = [ctypes.c_void_p]
    kernel.LocalFree.restype = ctypes.c_void_p
    try:
        return ctypes.string_at(dst.pbData, dst.cbData)
    finally:
        ctypes.memset(dst.pbData, 0, dst.cbData)
        kernel.LocalFree(dst.pbData)
        ctypes.memset(buf, 0, len(blob))


class KeyStore:
    def __init__(self, folder):
        self.folder = folder
        self.temp = {}

    def tokenfile(self, profile):
        ident = json.dumps([profile[k] for k in ("name", "wire", "base")], separators=(",", ":"))
        return self.folder / "keys" / (hashlib.sha256(ident.encode()).hexdigest() + ".bin")

    def get(self, profile):
        f = self.tokenfile(profile)
        if not WINDOWS:
            return self.temp.get(f, "")
        return protect(f.read_bytes(), True).decode("utf8") if f.is_file() else ""

    def put(self, profile, key):
        f = self.tokenfile(profile)
        if not key:
            if WINDOWS:
                f.unlink(missing_ok=True)
            else:
                self.temp.pop(f, None)
        elif WINDOWS:
            private_write(f, protect(key.encode("utf-8")))
        else:
            self.temp[f] = key


def shortcut():
    # Resolve the user's configured SendTo path, including redirected profiles.
    buf = ctypes.create_unicode_buffer(32768)
    if ctypes.windll.shell32.SHGetFolderPathW(None, 0x0009, None, 0, buf) != 0:
        raise OSError("SendTo")
    return Path(buf.value) / "RiceClick.lnk"


def registered():
    if not WINDOWS or DEV:
        return False
    import winreg

    try:
        for k, arg in ROOTS:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, k + r"\command") as key:
                if winreg.QueryValueEx(key, "")[0] != verb(arg):
                    return False
        return shortcut().is_file()
    except OSError:
        return False


def verb(arg):
    return f'"{EXE}" --explorer "{arg}"'


def shell_enable(enable, en=False):
    if not WINDOWS or DEV:
        raise RuntimeError("Explorer integration requires the Windows build")
    import winreg

    from PySide6.QtCore import QFile, QFileInfo

    hk = winreg.HKEY_CURRENT_USER
    send = shortcut()
    if send.exists() and Path(QFileInfo(str(send)).symLinkTarget()) != EXE:
        if enable:
            raise FileExistsError("A different RiceClick shortcut already exists in SendTo.")
    for k, arg in ROOTS:
        try:
            with winreg.OpenKey(hk, k) as h:
                owner = winreg.QueryValueEx(h, "RiceClickOwner")[0]
                if Path(owner) != EXE:
                    raise FileExistsError("Remove the other copy’s Explorer menu first.")
        except FileNotFoundError:
            try:
                with winreg.OpenKey(hk, k):
                    raise FileExistsError(k)
            except FileNotFoundError:
                pass
    if enable and not send.is_file():
        if not QFile.link(str(EXE), str(send)):
            raise OSError("Could not create SendTo shortcut")
    if not enable and send.is_file() and Path(QFileInfo(str(send)).symLinkTarget()) == EXE:
        send.unlink()
    for k, arg in ROOTS:
        if enable:
            with winreg.CreateKeyEx(hk, k, 0, winreg.KEY_SET_VALUE) as h:
                for field, value in [
                    ("RiceClickOwner", str(EXE)),
                    ("", "RiceClick" if en else "RiceClick 米粒右键"),
                    ("Icon", f'"{EXE}",0'),
                    ("MultiSelectModel", "Single"),
                ]:
                    winreg.SetValueEx(h, field, 0, winreg.REG_SZ, value)
            with winreg.CreateKeyEx(hk, k + r"\command", 0, winreg.KEY_SET_VALUE) as h:
                winreg.SetValueEx(h, "", 0, winreg.REG_SZ, verb(arg))
        else:
            for suffix in (r"\command", ""):
                try:
                    winreg.DeleteKey(hk, k + suffix)
                except FileNotFoundError:
                    pass
    ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)


def launch_files(argv):
    # Explorer supplies one quoted file or folder. The Send To shortcut supports multiple.
    args = argv[1:] if argv[:1] == ["--explorer"] else argv
    return [arg for arg in args if Path(arg).is_absolute()]
