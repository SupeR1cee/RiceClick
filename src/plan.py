"""Validate declarative recipes; user and AI input are both untrusted."""

import re
from pathlib import Path

from catalog import SPECS, TYPES, VIDEO
from common import (
    AUDIO_REQUIRED,
    OUTPUT_EXTENSIONS,
    SKIP_PACKAGES,
    SPECIAL,
    clean,
    color,
    dims,
    ext,
    fail,
    number,
    parts,
    toolname,
    tr,
)
from files import named
from media import probe


def validate(key, arg):
    a = arg.strip()
    desc = SPECS[key]
    if not desc["hint"]:
        if a:
            fail("该操作不支持附加参数", "Unexpected parameter for this operation")
        return ""
    if not a:
        a = desc["initial"]
    if not a or len(a) > 1500 or any(ord(c) < 32 for c in a):
        fail("缺少参数或含无效字符", "Missing or invalid parameter")
    limits = {
        "compress": (5, 50000),
        "jpg": (0, 12000),
        "mp4": (128, 8192),
        "vsize": (1, 4096),
        "logo": (1, 80),
        "vlogo": (1, 80),
        "contact": (2, 36),
        "pdfpng": (256, 4096),
        "pdfsmall": (256, 2400),
        "sheets": (0, 200000),
    }
    decimal = {
        "speed": (0.5, 2),
        "cover": (0, 86400),
        "frames": (0.1, 3600),
        "norm": (-30, -10),
        "silence": (0.1, 30),
        "denoise": (1, 30),
    }
    if key in limits:
        return str(number(a, *limits[key]))
    if key in decimal:
        return str(number(a, *decimal[key], decimal=True))
    if key in ("resize", "portrait"):
        size, c = parts(a, 2)
        dims(size)
        color(c)
        return size + "|" + c
    if key == "crop":
        dims(a)
    if key == "matte":
        color(a)
    if key == "vparams":
        size, fps, rate = parts(a, 3)
        dims(size, True)
        number(fps, 1, 120, True)
        number(rate, 64, 100000)
    if key == "aparam":
        rate, br = parts(a, 2)
        if (
            rate not in ("16000", "22050", "24000", "32000", "44100", "48000")
            or br not in ("32", "48", "64", "80", "96", "112", "128", "160", "192", "224", "256", "320")
            or (int(rate) < 32000 and int(br) > 160)
        ):
            fail(
                "请用 16000、22050、24000、32000、44100 或 48000 Hz 及标准 MP3 码率。低采样率最高 160 kbps。",
                "Use a standard sample rate and MP3 bitrate. At low rates 160 kbps is the maximum.",
            )
    if key == "gif":
        if "|" not in a and "｜" not in a:
            a += "|0"
        duration, start = parts(a, 2)
        number(duration, 0.1, 20, True)
        number(start, 0, 86400, True)
    if key == "clip":
        start, stop = parts(a, 2)
        if number(start, 0, 86400, True) >= number(stop, 0.01, 86400, True):
            fail("结束时间要晚于开始时间", "End must follow start")
    if key == "join":
        a = {"横向": "horizontal", "纵向": "vertical", "横": "horizontal", "竖": "vertical"}.get(a, a)
        if a not in ("horizontal", "vertical"):
            a = str(number(a, 1, 8))
    if key == "names" and (
        re.sub(r"\{n:\d{1,8}\}", "", a).strip(" .") != clean(re.sub(r"\{n:\d{1,8}\}", "", a), "")
        or len(a) > 100
        or a.startswith((".", " "))
    ):
        fail("请勿使用路径符号", "Use a short name without a path")
    if key == "extension":
        a = a.lstrip(".").lower()
        if a not in OUTPUT_EXTENSIONS:
            fail("只允许普通媒体、文档或压缩文件后缀", "Use a standard document, media or archive suffix")
    if key == "replace":
        old, new = parts(a, 2)
        if not old or (new and new != clean(new)):
            fail("请检查替换规则", "Check replacement rule")
    if key == "srt" and not re.fullmatch(r"auto|[a-z]{2,3}", a):
        fail("请填 auto 或语言代码", "Use auto or a language code")
    if key == "new" and (a != clean(a) or ext(Path(a)) not in ("md", "txt", "xlsx", "docx")):
        fail("请填 txt、md、docx 或 xlsx 文件名", "Choose a .txt, .md, .docx or .xlsx filename")
    if key == "folders":
        names = [x.strip() for x in re.split("[,，]", a)]
        if len(names) > 100 or any(not t or t != clean(t) or ext(Path(t)) in SKIP_PACKAGES for t in names):
            fail("请填 1–100 个普通文件夹名", "Enter 1–100 valid folder names")
        a = ",".join(names)
    if key == "format":
        family, pt, line = parts(a, 3)
        number(pt, 5, 100, True)
        number(line, 0.6, 5, True)
        if not family or len(family) > 55:
            fail("检查字体名称", "Check the font name")
    if key in ["mark", "vmark", "find"] and len(a) > 120:
        fail("请将参数缩短至 120 字以内", "Up to 120 characters")
    if key == "qr" and len(a.encode()) > 1400:
        fail("二维码内容超过 1400 字节", "QR content exceeds 1,400 bytes")
    return a


def cleansteps(value):
    if not isinstance(value, list) or not 1 <= len(value) <= 12:
        fail("需要 1 至 12 个动作", "Choose 1 to 12 steps")
    steps = []
    for step in value:
        if (
            not isinstance(step, dict)
            or not isinstance(step.get("op"), str)
            or step["op"] not in SPECS
            or not set(step) <= set(["op", "arg"])
        ):
            fail("出现未支持的操作", "Unknown action in recipe")
        key = step["op"]
        try:
            if not isinstance(step.get("arg", ""), str):
                fail("参数类型无效", "Invalid parameter type")
            a = validate(key, step.get("arg", ""))
        except ValueError as ex:
            raise ValueError(toolname(key) + " · " + str(ex))
        steps.append((key, a))
    return steps


OUTPUT = {
    "jpg": "jpg",
    "compress": "jpg",
    "png": "png",
    "webp": "webp",
    "portrait": "png",
    "cutout": "png",
    "crop": "png",
    "resize": "png",
    "private": "png",
    "mask": "png",
    "matte": "png",
    "logo": "png",
    "mark": "png",
    "ocr": "txt",
    "ocrtable": "xlsx",
    "palette": "txt",
    "readqr": "txt",
    "qr": "png",
    "join": "png",
    "mp3": "mp3",
    "flac": "flac",
    "m4a": "m4a",
    "wav": "wav",
    "norm": "wav",
    "stems": "wav",
    "silence": "wav",
    "denoise": "wav",
    "aparam": "mp3",
    "inspect": "txt",
    "cover": "jpg",
    "frames": "jpg",
    "contact": "jpg",
    "diagnose": "txt",
    "srt": "txt",
    "gif": "gif",
    "mp4": "mp4",
    "vparams": "mp4",
    "vsize": "mp4",
    "vlogo": "mp4",
    "vmark": "mp4",
    "merge": "pdf",
    "split": "pdf",
    "pdfimages": "pdf",
    "pdfpng": "png",
    "pdfsmall": "pdf",
    "wordpdf": "pdf",
    "word": "docx",
    "extract": "txt",
    "format": "docx",
    "compare": "txt",
    "sheets": "xlsx",
    "xlsx": "xlsx",
    "list": "xlsx",
    "dupes": "txt",
    "similar": "xlsx",
    "sizes": "txt",
    "find": "txt",
    "empty": "txt",
    "zip": "zip",
}
ONE = {
    "qr",
    "join",
    "pdfimages",
    "merge",
    "compare",
    "concat",
    "xlsx",
    "inspect",
    "dupes",
    "similar",
    "list",
    "sizes",
    "find",
    "empty",
    "zip",
}
NO_CHAIN = {"unzip", "new", "folders", "tree", "empty"}
REPORT = {"list", "sizes", "dupes", "find", "similar", "inspect", "diagnose", "palette"}


def newext(k, a, p):
    if k in ("clip", "speed", "concat"):
        return "mp4" if ext(p) in VIDEO else "wav"
    if k == "extension":
        return a
    if k == "new":
        return ext(Path(a))
    return OUTPUT.get(k, ext(p))


def resultname(k, a, p, i, origin=None):
    if k in ("names", "replace", "extension"):
        return named(k, a, p, i, origin)
    if k == "new":
        return a
    return clean(p.stem) + "." + newext(k, a, p)


def validate_order(steps, seq):
    if not seq or len(steps) < 2:
        return
    for i, (k, _) in enumerate(steps):
        if k in NO_CHAIN:
            fail("请单独执行新建、目录结构或解压操作", "Run create, directory or extract actions separately")
        if i > 0 and steps[i - 1][0] == "extension":
            fail("更改后缀只能作为最后一步", "Changing extension must be the last step")
        if i > 0 and steps[i - 1][0] == "gif" and SPECS[k]["kind"] == "image":
            fail("该步骤会丢失 GIF 动画，请单独处理", "This step would lose GIF animation")
        if k in REPORT and i != len(steps) - 1:
            fail("请将清单、分析或报告放在最后一步。", "Reports must be the final step.")
        if k == "zip" and i != len(steps) - 1:
            fail("打包必须放在最后一步", "Packaging must be the final step")


def preflight(k, p):
    if ext(p) in SPECIAL:
        return SPECIAL[ext(p)] + tr("专用格式，不支持转码", " proprietary format, unsupported")
    if k in AUDIO_REQUIRED or k == "concat" or SPECS[k]["kind"] == "video":
        try:
            info = probe(p)
        except Exception:
            return tr("媒体无法读取或已损坏", "Unreadable media")
        if k in AUDIO_REQUIRED:
            if not info["audio"]:
                return tr("没有音轨", "No audio stream")
            if k == "stems" and info["channels"] < 2:
                return tr("需要立体声音轨", "Stereo required")
        elif (SPECS[k]["kind"] == "video" or ext(p) in VIDEO) and not info["video"]:
            return tr("没有视频轨道", "No video stream")
    return ""


def eligible(k, files, first=True, tick=None):
    spec = SPECS[k]
    kind = spec["kind"]
    ok = []
    skip = []
    for i, p in enumerate(files):
        if tick:
            tick(i)
        if kind != "any" and ext(p) not in TYPES[kind]:
            why = (
                preflight(k, p)
                if ext(p) in SPECIAL and kind in ("video", "audio", "media")
                else tr("不适用", "Not applicable")
            )
        elif k in ("extension",) and ext(p) in SPECIAL:
            why = tr("专用音乐文件不可更改格式", "Proprietary format")
        else:
            why = preflight(k, p) if first and kind in ("video", "audio", "media") else ""
        if why:
            skip.append((p, why))
        else:
            ok.append(p)
    if not ok and k not in ["folders", "new", "qr", "empty", "tree"]:
        reasons = ", ".join(dict.fromkeys(v for _, v in skip[:8]))
        raise ValueError(toolname(k) + " · " + (reasons or tr("无适用文件", "No compatible file")))
    if k == "compare" and len(ok) != 2:
        fail("请选择两份文档", "Select two documents")
    if k == "concat" and (not 2 <= len(ok) <= 30 or len({ext(f) in VIDEO for f in ok}) > 1):
        fail("请选 2–30 个同类音频或视频", "Select 2–30 files, all audio or all video")
    return ok, skip
