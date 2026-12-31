"""Exercise the exact templates in the app, end to end, on local synthetic files."""

import json
import subprocess as sp
import tempfile
import zipfile
from pathlib import Path

from integration import arch, binroot, call, checkmedia, ffp, grid, png, root


def templates(*opts):
    return json.loads(sp.check_output([*arch, binroot / "RiceClick", "--examples", *opts], timeout=20))


zh = templates()
en = templates("--en")
assert len(zh) == len(en) == 10
for first, second in zip(zh, en):
    assert first["name"] != second["name"] and dict(first, name="") == dict(second, name="")
    assert first["schema"] == 1 and len(first["steps"]) <= 12
    call(dict(mode="validate", steps=first["steps"], sequence=first["sequence"]))
for template in (root / "examples").glob("*.riceclick"):
    assert json.loads(template.read_bytes()) in zh + en, template

with tempfile.TemporaryDirectory(prefix="RiceClick 示例 ") as d:
    tmp = Path(d)
    folder = tmp / "来源"
    folder.mkdir()
    a = folder / "封面 1.png"
    b = folder / "封面 2.png"
    png(a, 1200, 760)
    png(b, 340, 470)
    plain = folder / "demo.txt"
    plain.write_text(
        "RiceClick local preview.\nSample document 101\nValue 5722\nEmail test@example.com\nPhone 13812345678"
    )
    speech = folder / "speech.aiff"
    sp.run(
        [
            "/usr/bin/say",
            "-v",
            "Samantha",
            "-o",
            speech,
            "This is a sample recording. Please review the notes and share the results by tomorrow.",
        ],
        check=True,
    )
    clip = folder / "sample.mp4"
    ffp(
        "-filter_complex",
        "testsrc2=d=5:s=320x240:r=24",
        "-i",
        speech,
        "-c:v",
        "h264_videotoolbox",
        "-allow_sw",
        "1",
        "-c:a",
        "aac",
        "-b:v",
        "500k",
        clip,
    )
    before = grid(folder)

    def execute(recipe, files):
        req = dict(
            mode="preview", steps=recipe["steps"], paths=[str(f) for f in files], sequence=recipe["sequence"]
        )
        report = call(req)
        assert report["count"] and report["msg"]
        result = call(dict(req, mode="run", sig=report["sig"], parent=d))
        assert not result["issues"] and not result["skipped"] and result["generated"] > 0, result
        assert call(dict(mode="verify", out=result["out"], resultSignature=result["resultSignature"]))["ok"]
        return Path(result["out"])

    pdf = next(execute(dict(steps=[dict(op="wordpdf")], sequence=True), [plain]).glob("*.pdf"))
    screenshot = next(
        execute(dict(steps=[dict(op="pdfpng", arg="1800")], sequence=True), [pdf]).glob("*.png")
    )
    # No match must stop, never silently publish a purportedly redacted image.
    nothing = dict(mode="preview", steps=zh[3]["steps"], paths=[str(a)], sequence=True)
    call(dict(nothing, mode="run", sig=call(nothing)["sig"], parent=d), expect="no matches")
    shots = [a, b]
    samples = [shots, [clip], [folder], [screenshot], [pdf], shots, [speech], [speech], shots, [folder]]
    for idx, (recipe, files) in enumerate(zip(zh, samples)):
        out = execute(recipe, files)
        entries = [f for f in out.rglob("*") if f.is_file()]
        assert all(f.stat().st_size > 0 for f in entries), entries
        suffixes = {item.suffix for item in entries}
        if idx == 0:
            assert {"Cover_001.jpg", "Cover_002.jpg"}.issubset({x.name for x in entries})
            assert all(x.stat().st_size <= 500 * 1024 for x in entries if x.suffix == ".jpg")
            assert ".xlsx" in suffixes
        elif idx == 1:
            assert ".txt" in suffixes and sum(x.suffix == ".jpg" for x in entries) >= 2
        elif idx in (2, 8):
            with zipfile.ZipFile(next(out.glob("*.zip"))) as archive:
                names = archive.namelist()
                assert len(names) == (len(before) if idx == 2 else len(shots))
                assert idx != 2 or all("/" in name for name in names)
        elif idx in (3, 5):
            assert suffixes == {".jpg"} and len(entries) == 1
        elif idx == 4:
            assert "101" in entries[0].read_text()
        elif idx == 6:
            assert checkmedia(entries[0])["streams"][0]["codec_name"] == "aac"
        elif idx == 7:
            assert {".srt", ".txt", ".mp3"}.issubset(suffixes)
        elif idx == 9:
            assert len(entries) == 3 and ".xlsx" in suffixes
        assert before == grid(folder)
        print("PASS", idx + 1, en[idx]["name"], flush=True)
    print("PASS 10 bilingual built-in recipes, output checks and source preservation")
