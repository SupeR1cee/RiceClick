"""A few full workflows and their error/recovery paths. Uses local test data."""

import struct
import subprocess as sp
import tempfile
import zipfile
from pathlib import Path

from integration import call, checkmedia, ffp, png

with tempfile.TemporaryDirectory() as d:
    work = Path(d)
    inputs = work / "files"
    inputs.mkdir()
    img = inputs / "剪辑 2.png"
    png(img, 480, 360)
    img1 = inputs / "剪辑 1.png"
    png(img1, 430, 310)
    note = inputs / "sample.txt"
    note.write_text("用于问答的正文。Invoice amount 12.")
    note2 = inputs / "other.txt"
    note2.write_text("Second page")
    video = inputs / "demo.mp4"
    silent = inputs / "muted.mp4"
    ffp(
        "-filter_complex",
        "testsrc2=d=11:s=320x240:r=24",
        "-filter_complex",
        "anoisesrc=d=11:amplitude=0.004",
        "-ar",
        "44100",
        "-ac",
        "2",
        "-c:v",
        "h264_videotoolbox",
        "-allow_sw",
        "1",
        "-b:v",
        "1200k",
        "-c:a",
        "aac",
        video,
    )
    ffp("-i", video, "-an", "-c:v", "copy", silent)

    def task(ops, files, seq=True):
        req = dict(
            paths=[str(p) for p in files],
            mode="preview",
            steps=[dict(op=k, arg=a) for k, a in ops],
            sequence=seq,
        )
        p = call(req)
        r = call(dict(req, sig=p["sig"], mode="run", parent=d))
        assert r["issues"] == 0, r
        return Path(r["out"])

    for f, op in [(img, "resize"), (video, "vparams")]:
        r = call(dict(mode="reference", paths=[str(f)]))
        assert r["op"] == op
        task([(op, r["arg"])], [f])
    advice = call(dict(mode="advice", paths=[str(video), str(silent)]))
    assert silent.name in advice["message"] and video.name not in advice["message"]
    assert advice["message"].startswith("1 ") and "inspect" in advice["suggest"]
    report = task(
        [
            ("jpg", "180"),
            ("mark", "RiceClick 示例"),
            ("compress", "40"),
            ("names", "图_{n:008}"),
            ("list", ""),
        ],
        [img, img1],
    )
    a = report / "图_008.jpg"
    assert a.stat().st_size < 40960
    assert struct.unpack(">I", img1.read_bytes()[16:20])[0] == 430
    assert call(dict(mode="reference", paths=[str(a)]))["arg"].startswith("180x")
    assert "图_008.jpg" in call(dict(mode="question", paths=[str(next(report.glob("*.xlsx")))]))["text"]
    report = task([("pdfimages", ""), ("pdfpng", "640"), ("names", "Page_{n}"), ("zip", "")], [img, img1])
    assert set(zipfile.ZipFile(next(report.iterdir())).namelist()) == {"Page_001.png", "Page_002.png"}
    source = [str(note), str(note2)]
    r = call(dict(mode="question", paths=source))
    assert str(work) not in r["text"] and note.name not in r["text"]
    request = dict(
        mode="suggestPreview",
        paths=source,
        sig=r["sig"],
        action="rename",
        labels=[{"id": n, "label": "Same"} for n in [1, 2]],
    )
    assert "Same-2.txt" in call(request)["msg"]
    res = call(dict(request, mode="suggestCopy", parent=d))
    assert len(list(Path(res["out"]).iterdir())) == 2
    res = call(dict(request, action="group", mode="suggestCopy", parent=d))
    assert len(list((Path(res["out"]) / "Same").glob("*.txt"))) == 2
    for invalid in ["..", "x/y", "app.app", "user\nform", "folder:doc", "/tmp/escape", "file.command.app"]:
        req = dict(request, labels=[{"id": n, "label": invalid} for n in [1, 2]])
        call(req, "invalid")
    note2.write_text("changed")
    call(dict(request, mode="suggestCopy", parent=d), "changed")
    voice = inputs / "voice.aiff"
    sp.run(
        [
            "/usr/bin/say",
            "-v",
            "Samantha",
            "-o",
            voice,
            "This is an offline demonstration of our meeting transcript. Thank you.",
        ],
        check=True,
    )
    assert len(call(dict(mode="meeting", paths=[str(voice)]))["text"]) > 5
    prepared = task([("vsize", "1")], [video])
    assert next(prepared.glob("*.mp4")).stat().st_size <= 1024**2
    prepared = task([("denoise", "10"), ("norm", "-16"), ("m4a", "")], [video])
    assert checkmedia(next(prepared.glob("*.m4a")))["streams"][0]["codec_name"] == "aac"
    for f in [".mflac", ".kgm", ".qmc3", ".kgg", ".ncm"]:
        (inputs / ("test" + f)).touch()
    mixed = task([("mp3", "")], [inputs])
    assert len(list(mixed.glob("*.mp3"))) == 2
    report = (mixed / "Skipped.txt").read_text()
    assert "test.kgm" in report and "test.qmc3" in report and "No audio" in report
    print(
        "PASS: media checks, references, chained image export, ZIP, OCR, extracted-text Q&A, AI name validation, safe grouping, offline meeting, target size, audio pipeline, skipping"
    )
