#!/usr/bin/env python3
"""End-to-end tests. Local, isolated input fixtures, no user or vendor credentials."""

import hashlib
import json
import os
import shutil
import struct
import subprocess as sp
import sys
import tempfile
import traceback
import zipfile
import zlib
from pathlib import Path

root = Path(__file__).resolve().parents[1]
binroot = Path(os.getenv("RICE_BIN", root / "build/RiceClick.app/Contents/MacOS")).resolve()
worker = binroot / "RiceEngine"
arch = ["arch", "-x86_64"] if os.environ.get("RICE_INTEL") else []
tests = set()


def call(req, expect=None):
    p = sp.run(
        [*arch, worker],
        input=json.dumps(dict(lang="en", **req), ensure_ascii=False).encode(),
        stdout=sp.PIPE,
        stderr=sp.PIPE,
        timeout=140,
    )
    if p.returncode:
        raise RuntimeError((p.returncode, p.stderr[-850:]))
    r = json.loads(p.stdout)
    if expect:
        assert "error" in r and expect.lower() in r["error"].lower(), (r, expect)
        return
    assert not r.get("error"), r.get("error")
    return r


def png(path, w=420, h=260):
    def chunk(typ, data):
        b = typ + data
        return struct.pack("!L", len(data)) + b + struct.pack("!L", zlib.crc32(b))

    raw = b"".join(
        b"\0" + b"".join(bytes([x % 256, y % 256, (x + y) % 256]) for x in range(w)) for y in range(h)
    )
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack("!2L5B", w, h, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw))
        + chunk(b"IEND", b"")
    )


def run(k, inputs, a="", **opts):
    plan = [dict(op=k, arg=a)] if isinstance(k, str) else k
    req = dict(
        paths=list(map(str, inputs if isinstance(inputs, list) else [inputs])),
        steps=plan,
        mode="preview",
        **opts,
    )
    pre = call(req)
    if opts.get("render"):
        assert pre["sample"]["after"]
    result = call(dict(req, mode="run", parent=str(work), sig=pre["sig"]))
    assert result["issues"] == 0, result
    if not any(x["op"] in ["folders", "tree"] for x in plan):
        assert result["generated"] > 0, result
    out = Path(result["out"])
    call(dict(mode="verify", out=str(out), resultSignature=result["resultSignature"]))
    tests.update(x["op"] for x in plan)
    return out


def first(k, f, a="", **kw):
    return next(iter(sorted(run(k, f, a, **kw).iterdir())))


def checkmedia(f):
    return json.loads(
        sp.check_output(
            [
                *arch,
                binroot / "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "stream=codec_name,width,height,channels,sample_rate:format=duration",
                "-of",
                "json",
                str(f),
            ]
        )
    )


def ffp(*a):
    sp.run([*arch, str(binroot / "ffmpeg"), "-n", "-nostdin", "-loglevel", "error", *a], check=True)


def output(label, callback):
    try:
        r = callback()
        print("ok", label, flush=True)
        return r
    except Exception:
        traceback.print_exc()
        failed.append(label)
        print("FAIL", label, flush=True)


def grid(folder):
    return {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in folder.iterdir()
        if p.is_file() and not p.is_symlink()
    }


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="riceclick QA ") as temp:
        work = Path(temp)
        raw = work / "样例 data"
        raw.mkdir()
        failed = []
        pic = raw / "pic2.png"
        pic10 = raw / "pic10.png"
        pic1 = raw / "pic1.png"
        png(pic)
        png(pic1, 800, 500)
        png(pic10, 320, 240)
        hero = raw / "subject.png"
        shutil.copyfile(root / "src/assets/Mascot.png", hero)
        heic = raw / "手机.heic"
        sp.run(["/usr/bin/sips", "-s", "format", "heic", pic, "--out", heic], capture_output=True)
        if not heic.exists():
            raise RuntimeError("Cannot create HEIC fixture")
        table = raw / "table.csv"
        table.write_text("label,value\n=123,3\nJanuary,20\nFebruary,30")
        text = raw / "notes1.txt"
        text.write_text(
            "RiceClick Report\nPhone 13812345678\nEmail test@example.com\nMarket    Counts\nAlpha    220\nBravo    771\n你好，米饭。"
        )
        text2 = raw / "notes2.txt"
        text2.write_text("RiceClick Report 2\nNo sale")
        wav = raw / "signal.wav"
        vid = raw / "demo.mp4"
        no = raw / "silent.mp4"
        ffp("-filter_complex", "anoisesrc=d=2.6:amplitude=0.01", "-ac", "2", "-ar", "44100", wav)
        ffp(
            "-filter_complex",
            "testsrc2=d=2.6:s=320x240:r=20",
            "-i",
            wav,
            "-c:v",
            "h264_videotoolbox",
            "-allow_sw",
            "1",
            "-b:v",
            "1600k",
            "-c:a",
            "aac",
            vid,
        )
        ffp(
            "-filter_complex",
            "color=black:d=1.5:s=240x360:r=15",
            "-c:v",
            "h264_videotoolbox",
            "-allow_sw",
            "1",
            "-b:v",
            "900k",
            no,
        )
        audio = raw / "voice.aiff"
        sp.run(
            [
                "/usr/bin/say",
                "-v",
                "Samantha",
                "-o",
                str(audio),
                "Hello. This is a short sample for the audio transcription test.",
            ],
            check=True,
        )
        pdf = first("wordpdf", text)
        readable = first("pdfpng", pdf)
        doc = first("word", text)
        qrcode = first("qr", pic, "RiceClick-QR-101")
        special = raw / "test.kgm"
        special.touch()
        (raw / "empty").mkdir()
        (raw / "nested").mkdir()
        (raw / "nested" / "hello.txt").write_text("abc")
        (raw / "nested" / "symlink").symlink_to(text2)
        (raw / "copy.txt").write_bytes(text.read_bytes())
        before = grid(raw)
        for k, arg in [
            ("jpg", "220"),
            ("compress", "18"),
            ("webp", ""),
            ("crop", "100x90"),
            ("resize", "800x800|#ffffff"),
            ("private", ""),
            ("matte", "#c8ccff"),
            ("mark", "RiceClick 米饭"),
            ("palette", ""),
        ]:
            f = output(k, lambda: first(k, pic, arg, render=k in ["jpg", "compress", "crop", "mark"]))
            if f and k == "compress":
                assert f.stat().st_size <= 18 * 1024
        output("png-heic", lambda: run("png", heic))
        output("logo", lambda: run("logo", pic, logo=str(hero)))
        output("join", lambda: run("join", [pic, pic10, pic1], "2"))
        output("cutout", lambda: run("cutout", hero))
        output("portrait", lambda: run("portrait", hero))
        output("OCR", lambda: run("ocr", readable))
        output("OCR table", lambda: run("ocrtable", readable))
        output("mask", lambda: run("mask", readable))
        code = output("QR", lambda: first("readqr", qrcode))
        if code:
            assert code.read_text().strip() == "RiceClick-QR-101"
        output("merge", lambda: run("merge", [pdf, first("wordpdf", text2)]))
        output("split", lambda: run("split", pdf))
        output("pdfsmall", lambda: run("pdfsmall", pdf))
        output("pdfimages", lambda: run("pdfimages", [pic, hero]))
        output("format", lambda: run("format", doc))
        output("extract", lambda: run("extract", [pdf, doc, text]))
        output("compare", lambda: run("compare", [text, text2]))
        book = output("xlsx", lambda: first("xlsx", table))
        if book:
            assert b"<f>" not in zipfile.ZipFile(book).read("xl/worksheets/sheet1.xml")
            output("sheets", lambda: run("sheets", book, "1"))
        for op in ("sort", "months", "dupes", "list", "tree", "sizes", "empty", "find"):
            output(op, lambda: run(op, raw, "RiceClick" if op == "find" else ""))
        output("similar", lambda: run("similar", [pic, pic10]))
        output("new", lambda: run("new", raw, "New.docx"))
        output("folders", lambda: run("folders", raw, "A,B,C"))
        output("replace", lambda: run("replace", text, "notes|summary"))
        output("extension", lambda: run("extension", text, "md"))
        archive = output("zip", lambda: first("zip", raw))
        if archive:
            output("unzip", lambda: run("unzip", archive))
        multi = [
            {"op": "jpg", "arg": "180"},
            {"op": "compress", "arg": "20"},
            {"op": "names", "arg": "作品_{n}"},
            {"op": "list"},
        ]
        renamed = output("chain", lambda: run(multi, [pic, pic1, pic10]))
        if renamed:
            assert {p.name for p in renamed.glob("*.jpg")} == {"作品_001.jpg", "作品_002.jpg", "作品_003.jpg"}
            assert (
                "作品_001.jpg"
                in call({"mode": "sample", "paths": [str(next(renamed.glob("*.xlsx")))]})["text"]
            )
        other = output("independent", lambda: run(multi, [pic, pic1], sequence=False))
        if other:
            assert "pic1.png" in call({"mode": "sample", "paths": [str(next(other.rglob("*.xlsx")))]})["text"]
        output("inspect", lambda: run("inspect", [no, vid]))
        for k, arg in [
            ("mp4", "160"),
            ("vsize", "1"),
            ("vparams", "320x180|24|560"),
            ("vmark", "米饭"),
            ("clip", "0.1|1.4"),
            ("speed", "1.2"),
            ("gif", "1|0.2"),
            ("cover", "0.5"),
            ("frames", "1"),
            ("contact", "4"),
            ("diagnose", ""),
        ]:
            f = output(k, lambda: first(k, no if k == "diagnose" else vid, arg))
            if not f:
                continue
            if k == "vsize":
                assert f.stat().st_size <= 1024**2
            if k == "vparams":
                assert checkmedia(f)["streams"][0]["height"] == 180
            if k == "diagnose":
                assert "black_start:" in f.read_text()
        output("vlogo", lambda: run("vlogo", vid, logo=str(hero)))
        output("concat-video", lambda: run("concat", [vid, no]))
        output("concat-audio", lambda: run("concat", [wav, audio]))
        for k in ("norm", "silence", "stems", "aparam", "denoise", "mp3", "wav", "m4a", "flac"):
            result = output(k, lambda: run(k, wav))
            if result:
                if k == "stems":
                    assert len(list(result.glob("*.wav"))) == 2
                assert checkmedia(next(result.iterdir()))["streams"]
        sr = output("speech", lambda: run("srt", audio, "en"))
        if sr:
            transcript = next(sr.glob("*.txt")).read_text().strip()
            print("heard", transcript)
            assert len(transcript) > 5 and "-->" in next(sr.glob("*.srt")).read_text()
        call(dict(mode="preview", paths=[str(special)], steps=[dict(op="mp3")]), "proprietary")
        call(dict(mode="preview", paths=[str(no)], steps=[dict(op="mp3")]), "audio")
        call(dict(mode="preview", paths=[str(pic)], steps=[dict(op="mp3")]), "applicable")
        call(dict(mode="preview", paths=[str(pic)], steps=[dict(op="names", arg="../out")]), "path")
        call(dict(mode="preview", paths=[str(pic)], steps=[dict(op="run")]), "unknown")
        assert before == grid(raw)
        groups = set(
            json.loads((root / "src/catalog.json").read_text())["tools"][i]["op"]
            for i in range(call({"mode": "catalog"})["count"])
        )
        print("SUCCESSFUL", len(tests), "MISSING", groups - tests, "FAILURES", failed, flush=True)
        if failed or groups != tests:
            sys.exit(1)
