"""Offline Windows implementations. Dependency files must be inside the app."""

import functools
import math
import os
import subprocess
import tempfile
import threading
import time
from pathlib import Path

from PIL import Image, ImageOps

from common import MAX_PAGES, check_cancel, fail, tr

HERE = Path(__file__).resolve().parent
PACKED = (HERE / "catalog.json").exists()
ROOT = HERE.parent if PACKED else HERE.parents[1]


def tool_path(name):
    if name not in {"RiceSpeech", "ffmpeg", "ffprobe"}:
        fail("未知程序", "Unknown helper")
    if os.name == "nt":
        exe = (ROOT / "tools" if PACKED else ROOT / ".work/native/bin") / (name + ".exe")
    else:
        exe = ROOT / ".work" / ("speech" if name == "RiceSpeech" else "media/bin") / name
    if not exe.is_file():
        fail("缺少本机组件 " + name, "Missing component " + name)
    return exe


def model_path(name):
    if PACKED:
        return ROOT / "models" / name
    return ROOT / ".work" / ("models" if name.startswith("ch_") else "downloads") / name


def font_paths():
    folder = Path(os.environ.get("SYSTEMROOT", r"C:\Windows")) / "Fonts"
    return [HERE / "NotoSansSC.ttf"] + [
        folder / f for f in ["msyh.ttc", "msyhbd.ttc", "simhei.ttf", "simsun.ttc", "segoeui.ttf", "arial.ttf"]
    ]


def run_local(args, timeout, stderr, watch):
    check_cancel()
    cmd = [str(v) for v in args]
    if Path(cmd[0]) not in [tool_path(n) for n in ("ffmpeg", "ffprobe", "RiceSpeech")]:
        fail("无效的本机工具", "Invalid local tool")
    until = time.monotonic() + timeout
    with (
        tempfile.TemporaryFile() as err,
        subprocess.Popen(
            cmd,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=err,
        ) as proc,
    ):
        data = []

        def read():
            for line in proc.stdout:
                if watch:
                    watch(line)
                else:
                    data.append(line)

        thread = threading.Thread(target=read, daemon=True)
        thread.start()
        try:
            while proc.poll() is None:
                check_cancel()
                if time.monotonic() > until:
                    raise subprocess.TimeoutExpired(cmd, timeout)
                try:
                    proc.wait(timeout=0.15)
                except subprocess.TimeoutExpired:
                    pass
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
            thread.join()
        err.seek(0)
        if proc.returncode:
            msg = err.read().decode("utf-8", "replace").strip()[-340:]
            raise ValueError(msg or tr("处理失败，请检查源文件", "Failed to process input"))
        return err.read() if stderr else b"".join(data)


@functools.lru_cache(maxsize=3)
def net(name):
    import onnxruntime as ort

    opt = ort.SessionOptions()
    opt.intra_op_num_threads = min(4, os.cpu_count() or 2)
    opt.inter_op_num_threads = 1
    path = model_path(name)
    if not path.is_file():
        fail("识别模型缺失，请重新解压完整目录", "Missing model. Extract the whole archive.")
    return ort.InferenceSession(str(path), opt, providers=["CPUExecutionProvider"])


def infer(session, array):
    check_cancel()
    return session.run(None, {session.get_inputs()[0].name: array})[0]


def cutout(im, target):
    import numpy as np

    rgb = im.convert("RGB")
    arr = np.asarray(rgb.resize((320, 320), Image.Resampling.BILINEAR), dtype=np.float32) / 255.0
    arr = (arr - np.array([0.485, 0.456, 0.406], np.float32)) / np.array([0.229, 0.224, 0.225], np.float32)
    mask = infer(net("u2netp.onnx"), arr.transpose(2, 0, 1)[None, ...])[0, 0]
    span = np.ptp(mask)
    if span < 0.02:
        fail("未找到明显主体", "No clear subject")
    alpha = Image.fromarray(np.uint8(255 * (mask - mask.min()) / span)).resize(
        im.size, Image.Resampling.BILINEAR
    )
    from PIL import ImageChops

    rgb.putalpha(ImageChops.multiply(im.convert("RGBA").getchannel("A"), alpha))
    rgb.save(target)
    return {"ok": True}


def ocr(im, faces=False):
    import cv2
    import numpy as np

    cv2.setNumThreads(2)
    im = im.convert("RGB")
    im.thumbnail((2400, 2400))
    w, h = im.size
    bgr = cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2BGR)
    found = []
    if faces:
        cascade = cv2.CascadeClassifier()
        # Read as UTF-8 from Python, so an installation path can contain Chinese.
        data = (Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml").read_text("utf-8")
        store = cv2.FileStorage(data, cv2.FILE_STORAGE_READ | cv2.FILE_STORAGE_MEMORY)
        if not cascade.read(store.getFirstTopLevelNode()):
            fail("人脸模型不可用", "Face detection unavailable")
        store.release()
        for x, y, c, d in cascade.detectMultiScale(cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY), 1.1, 5):
            found.append([x / w, y / h, c / w, d / h])
    scale = min(1.5, 1472 / max(w, h))
    dw, dh = [max(32, round(side * scale / 32) * 32) for side in (w, h)]
    frame = cv2.resize(bgr, (dw, dh)).astype("float32") / 255.0
    frame = (frame - np.array([0.485, 0.456, 0.406], np.float32)) / np.array(
        [0.229, 0.224, 0.225], np.float32
    )
    score = infer(net("ch_PP-OCRv4_det_infer.onnx"), frame.transpose(2, 0, 1)[None, ...])[0, 0]
    contours = cv2.findContours((score > 0.29).astype("uint8"), cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)[0]
    boxes = []
    for contour in contours:
        x, y, c, d = cv2.boundingRect(contour)
        if min(c, d) < 3 or cv2.contourArea(contour) < 11:
            continue
        if float(score[y : y + d, x : x + c].max()) < 0.53:
            continue
        px, py = max(2, d * 0.40), max(2, d * 0.37)
        box = (
            max(0, int((x - px) * w / dw)),
            max(0, int((y - py) * h / dh)),
            min(w, math.ceil((x + c + px) * w / dw)),
            min(h, math.ceil((y + d + py) * h / dh)),
        )
        boxes.append(box)
    if len(boxes) > 900:
        fail("区域过多，请先裁剪图片。", "Too many text regions. Crop first.")
    rec = net("ch_PP-OCRv4_rec_infer.onnx")
    keys = [""] + rec.get_modelmeta().custom_metadata_map["character"].splitlines() + [" "]
    items = []
    for x, y, X, Y in sorted(boxes, key=lambda q: (round(q[1] / 12), q[0])):
        if X <= x or Y <= y:
            continue
        strip = bgr[y:Y, x:X]
        if Y - y > 1.65 * (X - x):
            strip = cv2.rotate(strip, cv2.ROTATE_90_COUNTERCLOCKWISE)
        width = min(1536, max(8, math.ceil(strip.shape[1] * 48 / strip.shape[0])))
        buf = np.zeros((1, 3, 48, max(width, 320)), dtype=np.float32)
        buf[0, :, :, :width] = (
            cv2.resize(strip, (width, 48)).transpose(2, 0, 1).astype("float32") / 127.5
        ) - 1
        probs = infer(rec, buf)[0]
        ids = probs.argmax(1)
        scores = probs.max(1)
        take = np.nonzero((ids != 0) & (ids != np.r_[-1, ids[:-1]]))[0]
        if len(take) == 0:
            continue
        txt = "".join(keys[ids[j]] for j in take).strip()
        conf = float(scores[take].mean())
        if txt and conf >= 0.48:
            items.append(dict(text=txt, confidence=conf, rect=[x / w, y / h, (X - x) / w, (Y - y) / h]))
    return {"items": items, "faces": found}


def textpdf(p, dst):
    from PySide6.QtGui import (
        QColor,
        QFont,
        QGuiApplication,
        QPageSize,
        QPainter,
        QPdfWriter,
        QTextLayout,
        QTextOption,
    )

    _app = QGuiApplication.instance() or QGuiApplication([])
    if os.name == "nt":
        from PySide6.QtGui import QFontDatabase

        if "Microsoft YaHei UI" not in QFontDatabase.families():
            QFontDatabase.addApplicationFont(str(HERE / "NotoSansSC.ttf"))
    pdf = QPdfWriter(str(dst))
    pdf.setPageSize(QPageSize(QPageSize.A4))
    pdf.setResolution(96)
    painter = QPainter(pdf)
    try:
        painter.setPen(QColor("#202b39"))
        y = 55
        pages = 1
        font = QFont(
            ("Microsoft YaHei UI" if "Microsoft YaHei UI" in QFontDatabase.families() else "Noto Sans SC")
            if os.name == "nt"
            else "PingFang SC"
        )
        font.setPixelSize(17)
        fmt = QTextOption()
        fmt.setWrapMode(QTextOption.WrapAtWordBoundaryOrAnywhere)
        from PySide6.QtCore import QPointF

        for par in p.read_text("utf-8").splitlines():
            check_cancel()
            line = QTextLayout(par or " ", font)
            line.setTextOption(fmt)
            line.beginLayout()
            while True:
                part = line.createLine()
                if not part.isValid():
                    break
                part.setLineWidth(pdf.width() - 112)
                if y + part.height() > pdf.height() - 50:
                    if pages >= MAX_PAGES:
                        fail("文字超过 500 页，请拆分。", "Over 500 pages. Split the input.")
                    pdf.newPage()
                    y = 55
                    pages += 1
                part.draw(painter, QPointF(55, y))
                y += part.height() * 1.37
            line.endLayout()
            y += 4
    finally:
        painter.end()
    return {"ok": True}


def native_op(p, mode, *extras):
    check_cancel()
    if mode in ("pdf", "pages"):
        import pypdfium2 as pdfium

        # Use bytes to avoid ANSI path limitations in some native libraries.
        if p.stat().st_size > 80 * 1024**2:
            fail("请拆分大于 80 MB 的 PDF", "Split PDFs larger than 80 MB")
        with pdfium.PdfDocument(p.read_bytes()) as doc:
            if len(doc) > MAX_PAGES:
                fail("最多 500 页", "Up to 500 pages")
            lines = []
            for i, page in enumerate(doc):
                check_cancel()
                try:
                    if mode == "pdf":
                        t = page.get_textpage()
                        try:
                            lines.append(t.get_text_range())
                        finally:
                            t.close()
                    else:
                        longest = max(page.get_size())
                        if longest <= 0:
                            fail("无效的 PDF 页面", "Invalid PDF page")
                        bitmap = page.render(scale=int(extras[1]) / longest)
                        try:
                            bitmap.to_pil().save(extras[0] / f"{i + 1:04}.png")
                        finally:
                            bitmap.close()
                finally:
                    page.close()
            return {"text": "\n".join(lines)}
    if mode == "textpdf":
        return textpdf(p, extras[0])
    if p.suffix.lower() in (".heif", ".heic"):
        import pi_heif

        pi_heif.register_heif_opener()
    with Image.open(p) as src:
        im = ImageOps.exif_transpose(src)
        if mode == "normalize":
            im.save(extras[0])
            return {"ok": True}
        if mode == "cut":
            return cutout(im, extras[0])
        if mode in ("ocr", "mask"):
            return ocr(im, mode == "mask")
        if mode == "qr":
            import cv2
            import numpy as np

            im.thumbnail((3000, 3000))
            rgb = cv2.cvtColor(np.asarray(im.convert("RGB")), cv2.COLOR_RGB2GRAY)
            reader = cv2.QRCodeDetector()
            try:
                ok, decoded, _, _ = reader.detectAndDecodeMulti(rgb)
                codes = [x for x in decoded if x] if ok else []
                if not codes:
                    codes = [reader.detectAndDecode(rgb)[0]]
            except (cv2.error, UnicodeError):
                codes = []
            return {"codes": list(dict.fromkeys(c for c in codes if c))}
    fail("不支持的处理方式", "Unknown native action")
