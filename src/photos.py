"""Static image operations. Do not mutate the source; strip EXIF on output."""

import datetime
import io
import math
import re
import tempfile
import warnings
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

from catalog import IMAGE
from common import PORTABLE, dims, ext, fail, native, parts

warnings.filterwarnings("error", category=Image.DecompressionBombWarning)
Image.MAX_IMAGE_PIXELS = 65000000


def checksize(size):
    if size[0] * size[1] > Image.MAX_IMAGE_PIXELS:
        fail("图像超过 6500 万像素", "Image exceeds 65 megapixels")


def load(p, white=False):
    with tempfile.TemporaryDirectory() as d:
        if ext(p) in ("heic", "heif"):
            q = Path(d) / "normalized.png"
            native(p, "normalize", q)
            p = q
        with Image.open(p) as src:
            checksize(src.size)
            im = ImageOps.exif_transpose(src).convert("RGBA")
        im.info.clear()
        return flat(im) if white else im


def flat(im, hexval="#ffffff"):
    if im.mode == "RGB":
        return im
    bg = Image.new("RGB", im.size, hexval)
    bg.paste(im, (0, 0), im.getchannel("A"))
    return bg


def compress(im, kb, target):
    im = flat(im)
    for _ in range(28):
        lo, hi = 45, 94
        best = None
        while lo <= hi:
            level = (lo + hi) // 2
            b = io.BytesIO()
            im.save(b, format="JPEG", quality=level, optimize=True)
            if b.tell() <= kb * 1024:
                best = b.getvalue()
                lo = level + 1
            else:
                hi = level - 1
        if best:
            target.write_bytes(best)
            return
        im = im.resize(tuple(max(1, int(s * 0.82)) for s in im.size), Image.Resampling.LANCZOS)
    fail("无法压到指定大小", "Cannot reach the requested size")


def font(size):
    if PORTABLE:
        from win_backend import font_paths

        for f in font_paths():
            if f.is_file():
                try:
                    return ImageFont.truetype(str(f), max(7, int(size)))
                except OSError:
                    continue
    for path in [
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/System/Library/Fonts/Hiragino Sans GB.ttc",
        "/System/Library/Fonts/Helvetica.ttc",
    ]:
        if Path(path).exists():
            return ImageFont.truetype(path, max(7, int(size)))
    return ImageFont.load_default()


def overlay(size, text=None, logo=None, percent=18):
    checksize(size)
    w, h = size
    surface = Image.new("RGBA", size)
    margin = max(2, int(min(w, h) * 0.035))
    if logo:
        piece = load(logo)
        piece.thumbnail((max(1, int(w * percent / 100)), max(1, h - 2 * margin)), Image.Resampling.LANCZOS)
        surface.alpha_composite(piece, (w - piece.width - margin, h - piece.height - margin))
    else:
        dr = ImageDraw.Draw(surface)
        pt = max(7, int(min(w, h) * 0.056))
        width = dr.textlength(text, font=font(pt))
        f = font(pt * min(1, (w - margin * 2) / max(1, width)))
        if dr.textlength(text, font=f) > w - margin * 2:
            fail("文字过长，请使用更短的水印", "Watermark is too wide. Shorten it.")
        dr.text(
            (w - margin, h - margin),
            text,
            font=f,
            fill=(255, 255, 255, 230),
            anchor="rb",
            stroke_width=max(1, int(f.size / 19)),
            stroke_fill=(0, 0, 0, 145),
        )
    return surface


def stamp_for(p):
    try:
        if ext(p) in IMAGE:
            with Image.open(p) as im:
                ex = im.getexif()
                tag = ex.get_ifd(34665).get(36867) or ex.get(36867) or ex.get(306)
                if tag:
                    return datetime.datetime.strptime(tag[:10], "%Y:%m:%d").strftime("%Y%m%d")
    except Exception:
        pass
    return datetime.datetime.fromtimestamp(p.stat().st_mtime).strftime("%Y%m%d")


def recognized_table(items):
    lines = []
    for x in sorted(items, key=lambda i: i["rect"][1] + i["rect"][3] / 2):
        left, top, width, height = x["rect"]
        middle = top + height / 2
        if not lines or abs(lines[-1][0] - middle) > height * 0.58:
            lines.append([middle, []])
        lines[-1][1].append((left, x["text"]))
    for _, line in lines:
        yield [cell for _, text in sorted(line) for cell in re.split(r"\s{2,}|\t|\s*\|\s*", text)]


def photo(k, a, p, target, selection):
    if k in ("ocr", "ocrtable", "readqr"):
        if k == "readqr":
            codes = native(p, "qr")["codes"]
            if not codes:
                fail("未读到二维码", "No QR code found")
            target.write_text("\n".join(codes))
            return
        items = native(p, "ocr")["items"]
        if not items:
            fail("未识别到文字", "No text recognized")
        if k == "ocr":
            target.write_text("\n".join(i["text"] for i in items))
        else:
            from documents import excel

            table = list(recognized_table(items))
            excel(target, table[0], table[1:])
        return
    im = load(p)
    if k in ("cutout", "portrait", "mask"):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d) / "input.png"
            im.save(tmp)
            if k == "mask":
                result = native(tmp, "mask")
                rects = result["faces"] + [
                    r["rect"]
                    for r in result["items"]
                    if re.search(
                        r"\d{7,}|\S+@\S+|身份证|手机号|证件号|银行卡|password|api.?key|token=|验证码|账号|住址|电话|联系地址|护照",
                        re.sub(r"[\s+()\-]", "", r["text"]),
                        re.I,
                    )
                ]
                if not rects:
                    fail(
                        "没有检测到目标，未输出。请人工核对。",
                        "No matches. No image exported. Review manually.",
                    )
                draw = ImageDraw.Draw(im)
                for x, y, w, h in rects:
                    dx = max(6, w * im.width * 0.06)
                    dy = max(6, h * im.height * 0.16)
                    draw.rectangle(
                        (
                            x * im.width - dx,
                            y * im.height - dy,
                            (x + w) * im.width + dx,
                            (y + h) * im.height + dy,
                        ),
                        fill="#142339",
                    )
            else:
                cropped = Path(d) / "foreground.png"
                native(tmp, "cut", cropped)
                im = load(cropped)
                if k == "portrait":
                    wh, col = parts(a, 2)
                    im = flat(ImageOps.fit(im, dims(wh), method=Image.Resampling.LANCZOS), col)
    elif k == "jpg":
        im = flat(im)
        if int(a) and im.width > int(a):
            im = im.resize((int(a), max(1, round(im.height * int(a) / im.width))), Image.Resampling.LANCZOS)
    elif k == "compress":
        compress(im, int(a), target)
        return
    elif k == "resize":
        wh, col = parts(a, 2)
        im = ImageOps.pad(flat(im, col), dims(wh), method=Image.Resampling.LANCZOS, color=col)
    elif k == "crop":
        im = ImageOps.fit(im, dims(a), method=Image.Resampling.LANCZOS)
    elif k == "matte":
        im = flat(im, a)
    elif k == "mark":
        im.alpha_composite(overlay(im.size, text=a))
    elif k == "logo":
        im.alpha_composite(overlay(im.size, logo=selection.logo, percent=int(a)))
    elif k == "palette":
        im.thumbnail((320, 320))
        pal = flat(im).quantize(colors=8)
        colors = pal.getpalette()
        target.write_text(
            "\n".join(
                "#%02X%02X%02X   %.1f%%" % (*colors[i * 3 : i * 3 + 3], 100 * n / (im.width * im.height))
                for n, i in sorted(pal.getcolors(), reverse=True)
            )
        )
        return
    elif k not in ("webp", "private", "png"):
        fail("未知图片操作", "Unknown image action")
    im.info.clear()
    im.save(target, quality=92)


def combine(pics, mode, target):
    if not pics or len(pics) > 100:
        fail("拼接需要 1–100 张图片", "Use 1–100 images")
    imgs = []
    for p in pics:
        im = load(p, True)
        im.thumbnail((2400, 2400))
        if sum(i.width * i.height for i in imgs) + im.width * im.height > 75000000:
            fail("拼图总像素过大，请分批", "Too many pixels. Use smaller batches.")
        imgs.append(im)
    if mode in ("vertical", "horizontal"):
        v = mode == "vertical"
        edge = min(1800, max((i.width if v else i.height) for i in imgs))
        sizes = [
            (edge, max(1, round(im.height * edge / im.width)))
            if v
            else (max(1, round(im.width * edge / im.height)), edge)
            for im in imgs
        ]
        w, h = (edge, sum(s[1] for s in sizes)) if v else (sum(s[0] for s in sizes), edge)
        checksize((w, h))
        out = Image.new("RGB", (w, h), "white")
        off = 0
        for im, sz in zip(imgs, sizes):
            out.paste(im.resize(sz, Image.Resampling.LANCZOS), (0, off) if v else (off, 0))
            off += sz[1] if v else sz[0]
    else:
        cols = min(int(mode), len(imgs))
        rows = math.ceil(len(imgs) / cols)
        w = min(1250, max(im.width for im in imgs))
        h = min(1250, max(im.height for im in imgs))
        checksize((cols * w, rows * h))
        out = Image.new("RGB", (cols * w, rows * h), "white")
        for i, im in enumerate(imgs):
            out.paste(ImageOps.pad(im, (w, h), color="white"), (i % cols * w, i // cols * h))
    out.save(target)


def qr(value, target):
    import qrcode

    qrcode.make(value, box_size=12, border=4).save(target)


def similar(files, dest, progressFn):
    if len(files) > 1200:
        fail("相似度比较每次最多 1200 张图片", "Compare at most 1,200 images")
    codes = []
    similar = []
    rejected = []
    for i, p in enumerate(files):
        progressFn(i)
        try:
            thumb = load(p, True).convert("L").resize((9, 8), Image.Resampling.LANCZOS)
            values = list(thumb.tobytes())
            bit = 0
            for y in range(8):
                for x in range(8):
                    a = y * 9 + x
                    bit = (bit << 1) | int(values[a] > values[a + 1])
            mean = sum(values) / len(values)
            for j, (code, m) in enumerate(codes):
                if code is None or abs(mean - m) > 46:
                    continue
                distance = bin(code ^ bit).count("1")
                if distance <= 6:
                    similar.append((i, j, distance))
                    if len(similar) > 20000:
                        fail("候选过多，请缩小范围", "Too many matches, narrow selection")
            codes.append((bit, mean))
        except (OSError, RuntimeError):
            rejected.append(p.name)
            codes.append((None, 0))
    return similar, rejected
