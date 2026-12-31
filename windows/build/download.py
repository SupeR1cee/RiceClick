"""Pinned HTTPS dependencies. The build uses a local cache outside of source control."""

import concurrent.futures
import hashlib
import json
import shutil
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / ".work" / "downloads"
WD = ROOT / "windows"
CACHE.mkdir(parents=True, exist_ok=True)
# Mirrors must supply the same bytes. The digest in the lock file is always enforced.
MIRRORS = {
    "lame-3.100.tar.gz": "https://distfiles.macports.org/lame/lame-3.100.tar.gz",
    "zlib.tar.gz": "https://github.com/madler/zlib/releases/download/v1.3.1/zlib-1.3.1.tar.gz",
}


def digest(p):
    with p.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def fetch(record):
    p = CACHE / record["file"]
    if p.parent != CACHE or not record["url"].startswith("https://"):
        raise ValueError("Unsafe dependency path")
    if p.is_file() and digest(p) == record["sha256"]:
        return p
    tmp = p.with_suffix(p.suffix + ".download")
    for attempt in range(4):
        try:
            mirror = MIRRORS.get(record["file"])
            url = mirror if attempt % 2 and mirror else record["url"]
            with urllib.request.urlopen(url, timeout=90) as src, tmp.open("wb") as f:
                if not src.url.startswith("https://"):
                    raise ValueError("Unexpected download protocol")
                shutil.copyfileobj(src, f, 512 * 1024)
            if digest(tmp) != record["sha256"]:
                raise ValueError("Bad checksum for " + p.name)
            tmp.replace(p)
            print("Verified", p.name, flush=True)
            return p
        except (OSError, ValueError) as exc:
            tmp.unlink(missing_ok=True)
            if attempt == 3:
                raise
            print("Retrying", p.name, type(exc).__name__, flush=True)
            time.sleep(1 << attempt)
    raise RuntimeError(p.name)


def fetch_all(items):
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        return list(pool.map(fetch, items))


def wheels():
    return json.loads((WD / "build" / "wheels.lock.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    fetch_all(wheels())
