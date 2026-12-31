"""Exercise the same packaged code on a clean Windows VM, using synthetic local files only."""

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "build/windows/RiceClick"
ONWIN = sys.platform == "win32"
if ONWIN:
    if Path(sys.executable).resolve().parent != (APP / "runtime").resolve():
        raise SystemExit(subprocess.call([str(APP / "runtime/python.exe"), "-I", "-X", "utf8", __file__]))
    os.environ["QT_PLUGIN_PATH"] = str(APP / "runtime/packages/PySide6/plugins")
else:
    sys.path[0:0] = [str(ROOT / "src"), str(ROOT / "windows/app")]
    os.environ["RICE_TEST_WINDOWS_BACKEND"] = "yes"
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
from assistant_api import (
    PROFILES,
    PROTOCOLS,
    decode,
    endpoint,
    local_plan,
    parse_recipe,
    request,
    step,
)
from client import Client
from design import HERE, TOOLS, style
from PIL import Image, ImageDraw, ImageFont
from platform_integration import (
    EXE,
    ROOTS,
    KeyStore,
    Settings,
    registered,
    shell_enable,
    shortcut,
)
from PySide6.QtCore import QTimer
from PySide6.QtGui import QImageReader
from PySide6.QtWidgets import QApplication, QCheckBox, QComboBox
from quick import QuickMenu
from tasks import run_job
from win_backend import tool_path

import engine
import media


def console(msg):
    print(msg, flush=True)


def require_block(fn):
    try:
        fn()
    except (ValueError, RuntimeError, OSError):
        return
    raise AssertionError("Expected refusal")


def runner(req):
    return engine.run(dict(lang="en", **req))


def api_tests():
    assert len(PROFILES) == 21 and len(PROTOCOLS) == 6
    for p in PROFILES:
        profile = dict(p)
        profile["model"] = profile["model"] or "demo"
        profile["base"] = (
            profile["base"]
            or (
                "https://example.invalid/chat/completions"
                if profile["wire"] == "azure"
                else "https://example.invalid/v1"
            )
        ).replace("{WorkspaceId}", "demo")
        req = request(profile, "FAKE-MARKER", "system", "local fixture")
        assert "FAKE-MARKER" not in req.full_url and b"FAKE-MARKER" not in req.data
        for b in (
            "http://example.invalid",
            "https://demo:password@example.invalid",
            "file:///C:/test",
            "https://example.invalid/?secret=x",
        ):
            require_block(lambda: endpoint(dict(profile, base=b)))
    for w in PROTOCOLS:
        message = {"role": "assistant", "content": "OK"}
        obj = {
            "choices": [{"message": message}],
            "message": message,
            "content": [{"text": "OK"}],
            "output": [{"type": "message", "content": [{"text": "OK"}]}],
            "candidates": [{"content": {"parts": [{"text": "OK"}]}}],
        }
        assert decode(w, obj) == "OK"
    for q, fmt, ops in [
        ("把这个音频文件转换为mp3", "wav", ["mp3"]),
        ("图片压到500KB，再生成文件清单", "png", ["compress", "list"]),
        ("检查媒体参数和音轨。", "mp4", ["inspect"]),
        ("把封面转成 JPG，宽度 900，再压到 500 KB。", "png", ["jpg", "compress"]),
        ("Convert to MP3", "wav", ["mp3"]),
        ("Compress to 500 KB, create a file list.", "png", ["compress", "list"]),
    ]:
        assert [r["op"] for r in local_plan(q, {fmt})["steps"]] == ops, q
    assert local_plan("不要转MP3", {"wav"}) is None
    require_block(lambda: parse_recipe({"steps": [{"op": "shell", "arg": "bad"}]}))
    console("PASS 21 provider slots / 6 protocol fixtures / offline requests")


def update_tests(app, win):
    import time
    from unittest.mock import patch

    import updates
    from PySide6.QtWidgets import QLabel
    from updates import (
        API,
        FEED,
        REPO,
        VERSION,
        ReleaseDialog,
        allowed_redirect,
        format_notes,
        read_release,
    )

    assert REPO == "https://github.com/SupeR1cee/RiceClick"

    def fixture(tag="v" + VERSION, **kwargs):
        obj = dict(
            tag_name=tag,
            html_url=REPO + "/releases/tag/" + tag,
            draft=False,
            prerelease=False,
            assets=[
                dict(
                    name="RiceClick-" + tag.removeprefix("v") + "-Windows-x64.zip", state="uploaded", size=100
                )
            ],
            body="## 这次更新\n- [Mac] 修复标题栏透出桌面的问题。\n- 只提醒适合当前系统的正式版本。\n- 如果最新发布只适用于另一平台，会查找最近可用的安装包。\n## What's new\n- [Mac] Restore native title bars.\n- Only show compatible updates.\n## Files\n- Ignore",
        )
        obj.update(kwargs)
        return json.dumps(obj).encode()

    sample = read_release(fixture(), "1.1.1")
    assert sample and sample.version == VERSION
    assert read_release(fixture("v1.0.0")) is None and read_release(fixture("v" + VERSION)) is None
    assert read_release(fixture("v1.10.0"), "1.9.99").version == "1.10.0"
    for raw in (
        b"{}",
        b"bad",
        b"[]",
        fixture("v2.0.1-beta"),
        fixture("v1.2.3/../release"),
        fixture("v9.0.0", prerelease=True),
        fixture("v9.0.0", draft=True),
        fixture("v2.0.0", html_url="https://example.invalid/"),
        fixture("v2.0.0", assets="invalid"),
    ):
        require_block(lambda: read_release(raw))
    assert format_notes(sample.body, True) == ["Only show compatible updates."]
    assert format_notes(sample.body, False) == [
        "只提醒适合当前系统的正式版本。",
        "如果最新发布只适用于另一平台，会查找最近可用的安装包。",
    ]
    assert format_notes("- [Mac] A\n- [Windows] B", True) == ["B"]
    foreign = dict(name="RiceClick-2.0.0-macOS-universal.dmg")
    for assets in (
        [],
        [foreign],
        [dict(name="RiceClick-1.9.0-Windows-x64.zip")],
        [dict(name="RiceClick-2.0.0-Windows-arm64.zip")],
        [dict(name="RiceClick-2.0.0-Windows-x64.zip", state="starter")],
        [dict(name="RiceClick-2.0.0-Windows-x64.zip", size=0)],
    ):
        assert read_release(fixture("v2.0.0", assets=assets)) is None
    other = fixture("v2.0.0", assets=[foreign])
    available = [
        json.loads(fixture("v1.9.0")),
        json.loads(fixture("v1.11.0")),
        json.loads(other),
        json.loads(fixture("v3.1.0")),
        json.loads(fixture("v1.12.0", draft=True)),
        json.loads(fixture("v1.14.1", prerelease=True)),
        {"tag_name": "fake"},
    ]
    feed = fixture("v2.0.0", assets=[foreign], previous_platform_releases=available)
    assert read_release(feed).version == "1.11.0"
    assert read_release(feed, current="1.11.0") is None
    assert format_notes("## 更新内容\n- **图像** [下载](https://example.invalid/)", False) == ["图像 下载"]
    assert allowed_redirect(REPO + "/releases/download/v1.1.1/RiceClick-update.json")
    for bad in [
        "http://github.com",
        "https://evil.invalid/f",
        "https://github.com/Other/RiceClick/releases/download/v1.1.1/RiceClick-update.json",
        "https://release-assets.githubusercontent.com.evil.invalid",
        "https://example.com@release-assets.githubusercontent.com/",
    ]:
        assert not allowed_redirect(bad)

    class Response:
        status = 200

        def __init__(self, raw=fixture("v1.3.1")):
            self.raw = raw

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def read(self, size):
            return self.raw[:size]

    with patch("urllib.request.build_opener") as factory:
        fake = factory.return_value
        fake.open.side_effect = [OSError(), Response()]
        assert updates.fetch_latest().version == "1.3.1"
        calls = [r.args[0] for r in fake.open.call_args_list]
        assert [req.full_url for req in calls] == [API, FEED]
        assert all(req.data is None and not req.has_header("Authorization") for req in calls)
    for replies, expected in (
        ([Response(other), Response(json.dumps(available).encode())], "1.11.0"),
        ([Response(other), Response(b"[]"), Response(other)], None),
        ([Response(other), OSError(), OSError()], None),
        ([OSError(), Response(feed)], "1.11.0"),
        ([Response(fixture("v" + VERSION))], None),
    ):
        with patch("urllib.request.build_opener") as factory:
            factory.return_value.open.side_effect = replies
            found = updates.fetch_latest()
            assert (found.version if found else None) == expected
            if len(replies) > 1 and isinstance(replies[0], Response):
                assert factory.return_value.open.call_args_list[1].args[0].full_url == updates.HISTORY
    console("PASS Windows platform selection, latest compatible version, history and offline fallback")
    win.go(7)
    app.processEvents()
    preview = ReleaseDialog(win, sample, "1.1.1")
    preview.show()
    app.processEvents()
    if ONWIN and os.getenv("GITHUB_ACTIONS") == "true" and os.getenv("RICE_UI_CAPTURE") == "1":
        proof = ROOT / ".work/ui-proof"
        proof.mkdir(parents=True, exist_ok=True)
        assert preview.grab().save(str(proof / "update-example.png"))
    preview.reject()
    app.processEvents()

    def wait_for(check):
        until = time.monotonic() + 6
        while not check() and time.monotonic() < until:
            app.processEvents()
            time.sleep(0.01)
        assert check()

    checker = win.updater
    checker.request(fetch=lambda: read_release(fixture("v1.2.1")))
    wait_for(lambda: checker.dialog is not None)
    assert any("1.2.1" in x.text() for x in checker.dialog.findChildren(QLabel))
    checker.dialog.reject()
    app.processEvents()
    checker.request(fetch=lambda: None)
    wait_for(lambda: checker.status == "current")
    assert checker.dialog is None

    def offline():
        raise OSError("offline")

    checker.request(fetch=offline)
    wait_for(lambda: checker.status == "failed")
    assert checker.dialog is None
    win.state["checkOnOpen"] = False
    checker.request(fetch=lambda: sample)
    assert not checker.running
    checker.request(manual=True, fetch=lambda: sample)
    wait_for(lambda: checker.dialog is not None)
    checker.dialog.reject()
    win.state["checkOnOpen"] = True
    win.go(0)
    console(
        "PASS stable version comparison, release and platform matching, alternate source, bilingual notes, launch dialog, offline, opt-out and manual check"
    )


def ui_tests(app, tmp):
    settings = Settings(tmp / "config", "zh")
    win = Client(settings)
    win.show()
    update_tests(app, win)
    for name in ("check.svg", "chevron.svg"):
        image = QImageReader(str(HERE / name)).read()
        assert not image.isNull() and image.width() > 0, name
    win.go(6)
    app.processEvents()
    check = win.main.findChildren(QCheckBox)[0]
    selected = check.grab().toImage()
    check.click()
    app.processEvents()
    assert check.grab().toImage() != selected
    check.click()
    win.main.findChild(QComboBox).showPopup()
    app.processEvents()
    win.main.findChild(QComboBox).hidePopup()
    win.go(4)
    app.processEvents()
    for kind, expected in [("image", "compress"), ("video", "inspect"), ("folder", "sort")]:

        def click_action():
            dialog = QApplication.activeModalWidget()
            assert isinstance(dialog, QuickMenu)
            dialog.buttons[1].click()

        picks = []
        win.pick = lambda op, folder: picks.append((op, folder))
        QTimer.singleShot(50, click_action)
        win.preview_menu(kind)
        assert picks == [(expected, kind == "folder")], (kind, picks)
        del win.pick
    console("PASS rendered controls and three file-type menus without processing example files")
    for n in [0, 1, 0]:
        win.language.tabs[n].click()
        for j in range(8):
            win.go(j)
            app.processEvents()
            assert not win.grab().isNull()
        assert win.en == bool(n)
    win.setGlass(False)
    app.processEvents()
    assert not win.property("glass")
    win.setGlass(True)
    app.processEvents()
    menu = QuickMenu([str(tmp / "example.mp4")], settings, win)
    assert menu.buttons[0].objectName() == "ask" and any("inspect" == b.objectName() for b in menu.buttons)
    QTimer.singleShot(20, menu.buttons[1].click)
    assert menu.exec() and menu.result_key == "inspect"
    hidden = Client(settings)
    invoked = []

    def click_first():
        popup = QApplication.activeModalWidget()
        assert isinstance(popup, QuickMenu)
        popup.buttons[1].click()

    from unittest.mock import patch

    import tasks

    with patch.object(tasks, "perform", lambda w, files, r: invoked.append((files, r["steps"][0]["op"]))):
        sample = str(tmp / "example.mp4")
        QTimer.singleShot(40, click_first)
        hidden.handle([sample])
        assert invoked == [([sample], "inspect")], invoked
    assert not hidden.isVisible()
    hidden.close()
    console("PASS dispatch after accepting a tool from both the visible and hidden parent windows")
    assert run_job(win, dict(mode="catalog"))["count"] == 71
    secrets = KeyStore(tmp / "config")
    fake = "Local-Only-Test-Fixture"
    secrets.put(PROFILES[0], fake)
    assert secrets.get(PROFILES[0]) == fake
    assert not secrets.get(dict(PROFILES[0], base="https://example.invalid/v1"))
    if ONWIN:
        assert fake.encode() not in secrets.tokenfile(PROFILES[0]).read_bytes()
    secrets.put(PROFILES[0], "")
    assert not secrets.get(PROFILES[0])
    win.close()
    app.processEvents()
    console("PASS 8 settings pages in both languages, glass switch, popup, worker, key isolation")
    if ONWIN:
        subprocess.run([str(EXE), "--self-test"], timeout=50, check=True)
        console("PASS native RiceClick.exe startup")
    if ONWIN and os.environ.get("GITHUB_ACTIONS") == "true":
        import winreg

        assert not registered() and not shortcut().exists()
        try:
            shell_enable(True)
            assert registered()
            if os.environ.get("RICE_UI_CAPTURE") == "1":
                proof_dir = ROOT / ".work/ui-proof"
                proof_dir.mkdir(parents=True, exist_ok=True)
                sample = tmp / "RiceClick.png"
                sample.write_bytes((ROOT / "src/assets/Mascot.png").read_bytes())
                target = tmp / "context-menu.bmp"
                # Isolate the app's language and history for the one selected, synthetic file.
                local = tmp / "appdata"
                Settings(local / "RiceClick", "zh").save()
                panel = tmp / "opened-popup.bmp"
                result = subprocess.run(
                    [ROOT / ".work/native/shellproof.exe", sample, target, EXE, panel],
                    timeout=42,
                    env=dict(os.environ, LOCALAPPDATA=str(local)),
                )
                print("Windows Shell context test result", result.returncode, flush=True)
                for bmp, name in [(target, "windows-shell.png"), (panel, "opened-popup.png")]:
                    if bmp.exists():
                        with Image.open(bmp) as capture:
                            capture.save(proof_dir / name)
                result.check_returncode()
                assert sample.read_bytes() == (ROOT / "src/assets/Mascot.png").read_bytes()
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, ROOTS[0][0] + r"\command") as k:
                assert str(EXE) in winreg.QueryValueEx(k, "")[0]
        finally:
            shell_enable(False)
        assert not registered() and not shortcut().exists()
        for path, _ in ROOTS:
            try:
                winreg.OpenKey(winreg.HKEY_CURRENT_USER, path)
            except FileNotFoundError:
                continue
            raise AssertionError("Left a registry entry")
        console("PASS per-user Explorer verbs and Send To registration / removal")


def test(work):
    src = work / "样例 data"
    src.mkdir()
    hero = src / "米粒.png"
    hero.write_bytes((ROOT / "src/assets/Mascot.png").read_bytes())
    img = src / "Photo 02.png"
    second = src / "Photo 11.png"
    Image.linear_gradient("L").convert("RGB").resize((620, 420)).save(img)
    second.write_bytes(img.read_bytes())
    sheet = src / "table.csv"
    sheet.write_text("item,value\n=10,450\nBeta,30\n", encoding="utf-8")
    pic = src / "screen.png"
    canvas = Image.new("RGB", (1100, 344), "white")
    fontpath = (
        Path(os.environ["SystemRoot"]) / "Fonts/arial.ttf"
        if ONWIN
        else Path("/System/Library/Fonts/Helvetica.ttc")
    )
    draw = ImageDraw.Draw(canvas)
    draw.multiline_text(
        (42, 28),
        "RiceClick   2026\nuser@example.com\nPhone  13812345678",
        fill="black",
        font=ImageFont.truetype(str(fontpath), 50),
        spacing=26,
    )
    canvas.save(pic)
    a = src / "稿子1.txt"
    b = src / "稿子2.txt"
    a.write_text("RiceClick invoice 123\nHello there", encoding="utf8")
    b.write_text("RiceClick second file", encoding="utf8")
    (src / "Empty").mkdir()

    def ff(*args):
        subprocess.run([tool_path("ffmpeg"), "-v", "error", "-nostdin", "-n", *args], timeout=45, check=True)

    wav = src / "voice.wav"
    video = src / "demo.mp4"
    silent = src / "silent.mp4"
    ff("-filter_complex", "anoisesrc=d=3:amplitude=0.01", "-ar", "44100", "-ac", "2", wav)
    ff(
        "-filter_complex",
        "testsrc2=d=3:s=320x240:r=24",
        "-i",
        wav,
        *media.ENC,
        "-b:v",
        "1200k",
        "-c:a",
        "aac",
        video,
    )
    ff("-i", video, "-an", "-c:v", "copy", silent)

    def snap():
        return {p.name: hashlib.sha256(p.read_bytes()).digest() for p in src.iterdir() if p.is_file()}

    originals = snap()
    done = set()

    def perform(op, files, argument=None, **options):
        ops = [step(op, argument)] if isinstance(op, str) else op
        paths = files if isinstance(files, list) else [files]
        req = dict(paths=list(map(str, paths)), steps=ops, mode="preview", **options)
        preview = runner(req)
        if options.get("render"):
            assert preview["sample"]["after"]
        result = runner(dict(req, mode="run", sig=preview["sig"], parent=str(work)))
        assert result["issues"] == 0, result
        folder = Path(result["out"])
        assert runner(dict(mode="verify", out=str(folder), resultSignature=result["resultSignature"]))["ok"]
        done.update(x["op"] for x in ops)
        return folder

    def first(*args, **opts):
        p = next(perform(*args, **opts).iterdir())
        assert p.stat().st_size
        return p

    pdf = first("wordpdf", a)
    word = first("word", a)
    assert "RiceClick" in first("extract", pdf).read_text(encoding="utf8")
    for k, arg in [
        ("jpg", "240"),
        ("png", ""),
        ("webp", ""),
        ("crop", "220x120"),
        ("resize", "400x300|#ffffff"),
        ("private", ""),
        ("matte", "#22aaff"),
        ("mark", "RiceClick"),
        ("palette", ""),
    ]:
        first(k, img, arg)
    assert first("compress", hero, "30", render=True).stat().st_size <= 30720
    first("logo", img, logo=str(hero))
    first("join", [img, second], "vertical")
    first("portrait", hero)
    first("cutout", hero)
    qr = first("qr", img, "rice-123")
    assert first("readqr", qr).read_text(encoding="utf8").strip() == "rice-123"
    assert "2026" in first("ocr", pic).read_text(encoding="utf8")
    first("mask", pic)
    first("ocrtable", pic)
    console("PASS images, offline OCR, face/PII mask, subject extraction, QR and target size")
    first("format", word, "Arial|12|1.5")
    first("merge", [pdf, first("wordpdf", b)])
    first("pdfsmall", pdf)
    first("split", pdf)
    first("pdfpng", pdf)
    first("pdfimages", [img, second])
    first("compare", [a, b])
    book = first("xlsx", sheet)
    assert b"<f>" not in zipfile.ZipFile(book).read("xl/worksheets/sheet1.xml")
    first("sheets", book, "1")
    for k in ("list", "dupes", "sizes", "empty"):
        first(k, src)
    for op in ("sort", "months"):
        folder = perform(op, src)
        copied = {f.name: hashlib.sha256(f.read_bytes()).digest() for f in folder.rglob("*") if f.is_file()}
        assert copied == originals, op
        assert all(f.is_dir() for f in folder.iterdir())
    perform("tree", src)
    perform("folders", src, "A,B")
    perform("new", src, "Report.docx")
    first("find", src, "RiceClick")
    first("similar", [img, second])
    first("extension", a, "md")
    first("replace", a, "稿子|test")
    for k in ("zip", "unzip"):
        if k == "zip":
            archive = first("zip", src)
        else:
            perform(k, archive)
    for name in ("nul.txt", "COM1.txt", "../outside", ".bad/file.txt", "AUX", "D:/test", "bad:stream"):
        z = work / "invalid.zip"
        with zipfile.ZipFile(z, "w") as out:
            out.writestr(name, b"demo")
        require_block(lambda: perform("unzip", z))
    console("PASS PDF, Office, archive safety, duplicate reporting and inventory")
    assert "silent.mp4" in runner(dict(mode="advice", paths=[str(video), str(silent)]))["message"]
    first("inspect", [video, silent])
    for k, arg in [
        ("mp4", "240"),
        ("vsize", "1"),
        ("vparams", "320x240|24|800"),
        ("clip", "0.1|1.5"),
        ("speed", "1.5"),
        ("vmark", "RiceClick"),
        ("cover", "0.5"),
        ("gif", "1|0"),
        ("frames", "1"),
        ("contact", "4"),
        ("diagnose", ""),
    ]:
        out = first(k, video, arg)
        if k == "vsize":
            assert out.stat().st_size <= 1024 * 1024
    first("vlogo", video, logo=str(hero))
    first("concat", [video, silent])
    first("concat", [wav, first("flac", wav)])
    for k in ["mp3", "flac", "m4a", "wav", "aparam", "norm", "denoise", "stems", "silence"]:
        out = first(k, wav)
        assert media.probe(out)["audio"], k
    subtitles = perform("srt", wav, "en")
    assert {x.suffix for x in subtitles.iterdir()} == {".txt", ".srt"}
    require_block(lambda: perform("mp3", silent))
    for suffix in ["ncm", "qmc3", "kgg", "kgm", "mflac"]:
        p = work / ("protected." + suffix)
        p.touch()
        require_block(lambda: perform("mp3", p))
    console("PASS video, audio, offline transcription, proprietary format and missing track checks")
    cases = {
        "prepare-images": [img, second],
        "video-check": video,
        "sort-pack": src,
        "review-redactions": pic,
        "scan-ocr": pdf,
        "stitch": [img, second],
        "clean-audio": wav,
        "subtitles": wav,
        "date-archive": [img, second],
        "folder-check": src,
    }
    for key, files in cases.items():
        for lang in ("en", "zh"):
            r = parse_recipe(
                json.loads((ROOT / "examples" / f"{key}.{lang}.riceclick").read_text("utf8")), True
            )
            if lang == "en":
                perform(r["steps"], files, sequence=r["sequence"])
    assert set(TOOLS) == done, sorted(set(TOOLS) - done)
    assert snap() == originals
    console(f"PASS all {len(done)} local actions and 10 recipes, unchanged originals")


def main():
    if ONWIN:
        assert (APP / "runtime") in Path(sys.executable).resolve().parents
    app = QApplication.instance() or QApplication([])
    style(app)
    api_tests()
    with tempfile.TemporaryDirectory(prefix="RiceClick QA ") as d:
        tmp = Path(d)
        ui_tests(app, tmp)
        test(tmp)


if __name__ == "__main__":
    main()
