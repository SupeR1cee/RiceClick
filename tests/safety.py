"""Destructive-path, API-boundary, cancellation and non-regression checks on synthetic data."""

import json
import shutil
import stat
import subprocess as sp
import tempfile
import zipfile
from pathlib import Path

from integration import arch, call, grid, png, worker

with tempfile.TemporaryDirectory() as td:
    folder = Path(td)
    src = folder / "source"
    src.mkdir()
    originals = []
    for name in ["测试1.txt", "测试10.txt", "测试2.txt"]:
        f = src / name
        f.write_text("original " + name)
        originals.append(f)
    secret = folder / "outside"
    secret.write_text("unrelated")
    sym = src / "link.txt"
    sym.symlink_to(secret)
    (src / ".hidden").write_text("skip")
    before = grid(src)

    def req(steps, paths=None, mode="preview", **opts):
        if paths is None:
            paths = [src]
        return dict(paths=list(map(str, paths)), mode=mode, steps=steps, **opts)

    request = req([dict(op="names", arg="旅行_{n:007}"), dict(op="list")])
    info = call(request)
    assert info["count"] == 3
    assert info["filenames"] == ["测试1.txt", "测试2.txt", "测试10.txt"]
    assert "旅行_007.txt" in info["msg"]

    def go(q, signature=None, expect=None):
        return call(dict(q, mode="run", sig=signature or call(q)["sig"], parent=td), expect=expect)

    r = go(request, info["sig"])
    result = Path(r["out"])
    assert (result / "旅行_008.txt").read_text() == "original 测试2.txt"
    assert (result / "旅行_009.txt").read_text() == "original 测试10.txt"
    check = dict(mode="verify", out=str(result), resultSignature=r["resultSignature"])
    assert call(check)["ok"]
    (result / "manual.txt").write_text("left here by user")
    call(check, "changed")
    msg = call(dict(mode="sample", paths=[str(next(result.glob("*.xlsx")))]))["text"]
    assert "旅行_007" in msg and str(src) not in msg and td not in msg
    (src / "late.txt").write_text("new item")
    go(request, info["sig"], "selection changed")
    (src / "late.txt").unlink()
    call(req([dict(op="names", arg="new")], [sym]), "original")
    for step, phrase in [
        (dict(op="names", arg="../oops"), "path"),
        (dict(op="new", arg="/tmp/blocked.txt"), "filename"),
        (dict(op="names", arg="bad\nlabel"), "invalid"),
        (dict(op="folders", arg="1,../outside"), "valid"),
        (dict(op="extension", arg="sh"), "standard"),
        (dict(op="speed", arg="2;ls"), "number"),
        (dict(op="srt", arg="--help"), "language"),
        (dict(op="clip", arg="4|1"), "end must"),
        (dict(op="zip", arg="/test"), "unexpected"),
        (dict(op="jpg", arg="NaN"), "number"),
        (dict(op="unknown"), "unknown"),
    ]:
        call(req([step]), phrase)
    for path in ["../outside", "/escape", "ok/../../outside", "App.app/Contents/x", "link", "dir/safe:bad"]:
        pack = folder / "unsafe.zip"
        with zipfile.ZipFile(pack, "w") as z:
            if path == "link":
                item = zipfile.ZipInfo("symlink")
                item.external_attr = (stat.S_IFLNK | 0o777) << 16
                z.writestr(item, str(secret))
            else:
                z.writestr(path, "no")
        go(req([dict(op="unzip")], [pack]), expect="archive")
    assert secret.read_text() == "unrelated"
    for k in ["new", "folders"]:
        target = go(req([dict(op=k, arg="safe.md" if k == "new" else "Alpha,Beta")]))
        assert len(list(Path(target["out"]).iterdir())) == (1 if k == "new" else 2)
    assert before == grid(src)
    # Cancel a long batch using the worker's normal termination path.
    batch = folder / "long"
    batch.mkdir()
    png(batch / "sample.png", 980, 710)
    for j in range(20):
        shutil.copyfile(batch / "sample.png", batch / f"sample{j}.png")
    req1 = req([dict(op="compress", arg="25")], [batch])
    params = dict(req1, mode="run", sig=call(req1)["sig"], parent=str(batch), lang="en")
    proc = sp.Popen([*arch, worker], stdin=sp.PIPE, stdout=sp.PIPE, stderr=sp.PIPE)
    proc.stdin.write(json.dumps(params).encode())
    proc.stdin.close()
    for line in proc.stderr:
        if b"RICE:" in line:
            proc.terminate()
            break
    proc.wait(timeout=32)
    reply = json.loads(proc.stdout.read())
    assert reply.get("cancelled"), reply
    assert not list(batch.glob(".riceclick-*")) and not list(batch.glob("RiceClick-*"))
    assert len(list(batch.iterdir())) == 21
    print(
        "PASS: natural names, inventory privacy, unchanged inputs, modified-output guard, untrusted recipes, archive handling, cancellation"
    )
