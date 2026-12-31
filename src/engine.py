"""RiceClick local worker. One JSON request and response. No shell or user-supplied code."""

import base64
import datetime
import hashlib
import io
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

import documents as docs
import media
from catalog import AUDIO, DOC, IMAGE, SPECS, TYPES, VIDEO
from common import (
    MAX_FILES,
    SKIP_PACKAGES,
    Cancelled,
    Selection,
    allow_root,
    cancelled,
    clean,
    configure,
    ext,
    fail,
    fmt_size,
    inside_path,
    link_like,
    natural,
    pos,
    progress,
    same,
    toolname,
    tr,
    uniq,
)
from files import group_action, localcopy, named
from photos import combine, load, photo, qr
from plan import ONE, REPORT, cleansteps, eligible, newext, resultname, validate_order


def short_error(e):
    if isinstance(e, subprocess.TimeoutExpired):
        return tr("本地处理超时", "Local processing timed out")
    if isinstance(e, PermissionError):
        return tr(
            "访问被拒绝，请检查所选文件或更换输出位置",
            "Access denied. Check the selected file or change output folder.",
        )
    if isinstance(e, FileNotFoundError):
        return tr("文件已移动或组件缺失，请重新选择。", "Missing file or component. Select again.")
    return (str(e).strip() or type(e).__name__)[:380]


def artifacts(d):
    result = []
    for root, dirs, files in os.walk(d, followlinks=False):
        dirs.sort(key=natural)
        for f in sorted(files, key=natural):
            path = Path(root) / f
            if not path.is_symlink() and path.is_file():
                result.append(path)
    return result


def output_map(out):
    return {p: p.relative_to(out) for p in artifacts(out)}


def bundle_stat(d):
    # History may only offer Trash on freshly generated, unchanged output folders.
    if link_like(d) or not d.is_dir():
        fail("找不到原输出目录", "Output directory unavailable")
    sig = hashlib.sha256()
    for root, dirs, files in os.walk(d, followlinks=False, onerror=lambda e: (_ for _ in ()).throw(e)):
        parent = Path(root)
        dirs.sort()
        for name in sorted(dirs + files):
            p = parent / name
            if name == ".DS_Store" and not p.is_symlink() and p.is_file():
                continue
            if link_like(p):
                fail("结果中含链接，不能自动撤销", "Links in output. Cannot undo automatically.")
            st = p.lstat()
            sig.update(
                repr(
                    (
                        str(p.relative_to(d)),
                        st.st_ino,
                        st.st_mode,
                        st.st_size,
                        st.st_mtime_ns if p.is_file() else 0,
                    )
                ).encode()
            )
    return sig.hexdigest()


def context(sel):
    if len(sel.files) > 20:
        fail("一次最多选 20 份材料", "Select at most 20 documents at once")
    if not sel.files:
        fail("没有可读材料", "No files selected")
    per = 20000 // len(sel.files)
    parts = []
    for i, p in enumerate(sel.files):
        progress(i, len(sel.files), p.name)
        if ext(p) in TYPES["media"]:
            txt = media.describe(media.probe(p))
        else:
            txt = docs.check_text(p)
        parts.append(
            f"[{i + 1}] " + (txt if len(txt) <= per else txt[:per] + tr("…（截断）", "… (truncated)"))
        )
    return "\n\n".join(parts)


def reference(p):
    if ext(p) in IMAGE:
        im = load(p)
        return dict(op="resize", arg=f"{im.width}x{im.height}|#FFFFFF")
    if ext(p) in VIDEO:
        x = media.probe(p)
        return dict(
            op="vparams",
            arg=f"{x['width'] // 2 * 2}x{x['height'] // 2 * 2}|{x['fps'] or 30:g}|{max(64, min(100000, x['bitrate'] or 3500))}",
        )
    if ext(p) in AUDIO:
        x = media.probe(p)
        rate = min([16000, 22050, 24000, 32000, 44100, 48000], key=lambda z: abs(z - x["sample"]))
        br = min([64, 80, 96, 112, 128, 160, 192, 224, 256, 320], key=lambda z: abs(z - x["bitrate"]))
        if rate < 32000:
            br = min(br, 160)
        return dict(op="aparam", arg=f"{rate}|{br}")
    fail("参考文件应为普通图片、视频或音频。", "Use a regular image, video or audio file as reference.")


def compatible_output_path(dest, p, k, a, i, origin=None):
    return uniq(dest / resultname(k, a, p, i, origin))


def individual(k, a, source, target, sel, i):
    spec = SPECS[k]
    if spec["group"] == "image":
        photo(k, a, source, target, sel)
    elif spec["group"] in ("media", "sound"):
        media.process(k, a, source, target, sel)
    elif spec["group"] == "doc":
        docs.doc_action(k, a, source, target)
    elif k == "unzip":
        docs.unpack(source, uniq(target.parent / clean(source.stem)))
    elif k in ["names", "extension", "replace"]:
        localcopy(source, target)
    else:
        fail("未实现的操作", "Action unavailable")


def batch(k, a, src, rel, sel, dest, tick):
    out = dest / (toolname(k).replace("/", "-") + "." + newext(k, a, src[0] if src else Path("item")))
    if k == "qr":
        qr(a, out)
    elif k == "join":
        combine(src, a, out)
    elif k == "compare":
        docs.compare(src, out)
    elif k == "concat":
        media.concat(src, out)
    elif k == "merge":
        docs.combine_pdf(src, out)
    elif k == "pdfimages":
        docs.pdf_pictures(src, out)
    elif k == "xlsx":

        def rows():
            for idx, p in enumerate(src):
                tick(idx)
                for sheet, line in docs.rows(p):
                    yield [p.name, sheet] + line

        docs.excel(out, [tr("文件", "File"), tr("工作表", "Sheet"), tr("数据 →", "Data →")], rows())
    elif k == "inspect":
        lines = []
        for i, p in enumerate(src):
            tick(i)
            try:
                lines.append(str(rel[p]) + "\n" + media.describe(media.probe(p)))
            except Exception as e:
                lines.append(str(rel[p]) + " · " + short_error(e))
        out.write_text("\n\n".join(lines))
        return lines[:4]
    else:
        return group_action(k, a, src, rel, sel, dest, tick)
    return []


def thumb(p):
    image = load(p, True)
    image.thumbnail((620, 410), Image.Resampling.LANCZOS)
    b = io.BytesIO()
    image.save(b, format="JPEG", quality=84)
    return base64.b64encode(b.getvalue()).decode("ascii")


def sample_preview(sel, k, a, p):
    if k not in (
        "jpg",
        "png",
        "webp",
        "compress",
        "mark",
        "logo",
        "crop",
        "resize",
        "private",
        "mask",
        "portrait",
        "cutout",
        "matte",
        "cover",
        "vmark",
        "vlogo",
    ):
        return None
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        if k in ["cover", "vmark", "vlogo"]:
            frame = d / "original.jpg"
            media.frame(p, float(a) if k == "cover" else 0, frame)
            if k == "cover":
                return dict(after=thumb(frame), hint=tr("封面预览", "Cover preview"))
            k = {"vmark": "mark", "vlogo": "logo"}[k]
            p = frame
        src = load(p)
        w, h = src.size
        del src
        target = compatible_output_path(d, p, k, a, 0)
        photo(k, a, p, target, sel)
        with Image.open(target) as im:
            info = f"{im.width} × {im.height} · {fmt_size(target.stat().st_size)}"
        return dict(
            before=thumb(p),
            after=thumb(target),
            hint=f"{w} × {h} · {fmt_size(p.stat().st_size)}   →   {info}",
        )


def preview(sel, steps, seq, render):
    validate_order(steps, seq)
    labels = []
    current = sel.files
    sample = None
    for i, (k, a) in enumerate(steps):
        desc = SPECS[k]
        if k in ("logo", "vlogo") and not sel.logo:
            fail("请选择一张水印图", "Choose a watermark image")
        if k in ("tree", "empty") and not sel.dirs:
            fail("请选中文件夹", "Select a folder")
        orig = not seq or i == 0
        files = sel.files if orig else current

        def tick(j):
            if len(files) > 10 and j % 5 == 0:
                progress(j, len(files), tr("检查文件", "Checking") + " · " + files[j].name)

        active, skips = eligible(k, files, orig, tick)
        name = toolname(k)
        labels.append(
            f"{i + 1}. {name}  ·  {len(active)}" + tr(" 项", " items") + ("   " + a[:108] if a else "")
        )
        if skips:
            labels.append(tr("跳过", "Skip") + " " + str(len(skips)))
            labels.extend("   " + p.name + " · " + why for p, why in skips[:5])
        if k in ("names", "replace", "extension"):
            labels.extend(
                "   "
                + p.name
                + "  →  "
                + named(
                    k,
                    a,
                    p,
                    j,
                    sel.files[j]
                    if j < len(sel.files) and not p.is_absolute() and len(sel.files) == len(active)
                    else None,
                )
                for j, p in enumerate(active[:5])
            )
        if k in ("merge", "concat", "pdfimages", "compare", "join"):
            labels.append("   " + " → ".join(p.name for p in active[:6]))
        if k in ("names",) and ("{shot}" in a or "{拍摄日期}" in a):
            labels.append(tr("无拍摄日期时用修改日期。", "Modification date if EXIF date is missing."))
        if k in (
            "stems",
            "mask",
            "extension",
            "word",
            "wordpdf",
            "pdfsmall",
            "ocrtable",
            "srt",
            "xlsx",
            "unzip",
        ):
            labels.append(
                {
                    "mask": tr("自动遮挡可能有遗漏，分享前请核对。", "Review redactions before sharing."),
                    "extension": tr("只改文件后缀，不转换内容。", "The file content is unchanged."),
                    "stems": tr(
                        "立体声中置增强和左右差分，只能近似分离。",
                        "Center enhancement and side channel. This is an approximation.",
                    ),
                    "word": tr("提取纯文字，不保留复杂版式。", "Plain text only."),
                    "wordpdf": tr(
                        "按纯文字重新排版，不保留原版式和图片。",
                        "Reflows text; does not preserve images or layout.",
                    ),
                    "pdfsmall": tr(
                        "图像版会失去可选文字和表单，可能变大。",
                        "Rasterized; loses text and forms and may grow.",
                    ),
                    "ocrtable": tr(
                        "按文字位置估算行列，请核对。", "Approximate cells from OCR. Check the result."
                    ),
                    "srt": tr(
                        "本机识别，最多 3 小时。请核对人名和时间。",
                        "Offline, up to 3 hours. Review timing and names.",
                    ),
                    "xlsx": tr(
                        "追加工作表行并标注来源，读取缓存值。",
                        "Appends sheet rows with provenance and cached values.",
                    ),
                    "unzip": tr(
                        "拒绝路径、应用、链接与加密归档。",
                        "Applications, unsafe paths, links and encrypted entries are blocked.",
                    ),
                }[k]
            )
        if desc["group"] == "image" and k != "qr" and any(ext(f) == "gif" for f in active):
            labels.append(tr("动图仅处理首帧。", "Only the first frame of a GIF is processed."))
        if render and orig and sample is None and active:
            try:
                sample = sample_preview(sel, k, a, active[0])
            except Exception as ex:
                labels.append(tr("预览不可用", "Preview unavailable") + " · " + short_error(ex))
        if seq:
            if k in ONE:
                current = [Path("Result." + newext(k, a, active[0] if active else Path("item")))]
            else:
                current = [Path(resultname(k, a, p, j)) for j, p in enumerate(active)]
    return labels, sample


def execute(sel, steps, seq, root, folderName, progressFn=progress):
    allow_root(root)
    if not root.is_dir() or link_like(root):
        fail("请选择其他输出目录", "Choose another output folder")
    name = (
        "RiceClick-"
        + (clean(folderName) + "-" if folderName.strip() else "")
        + datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    )
    notes = []
    issues = []
    skips = []
    n = len(steps)
    with tempfile.TemporaryDirectory(prefix=".riceclick-", dir=root) as temp:
        area = Path(temp)
        final = area / "result"
        final.mkdir(mode=0o700)
        prev = sel.rel.copy()
        origins = {p: p for p in sel.files}
        for index, (k, a) in enumerate(steps):
            stage = area / ("step" + str(index))
            stage.mkdir()
            source = prev if seq else sel.rel
            current = list(source)

            def tick(i):
                progressFn(
                    index * 1000 + int(i * 1000 / max(1, len(current))),
                    n * 1000,
                    f"{index + 1}/{n}  {toolname(k)}  ·  {min(i + 1, max(1, len(current)))}/{max(1, len(current))}",
                )

            tick(0)
            active, skipped = eligible(k, current, True)

            def media_progress(j, fraction):
                pc = min(99, int(fraction * 100))
                progressFn(
                    index * 1000 + int(1000 * (j + fraction) / max(1, len(active))),
                    n * 1000,
                    f"{toolname(k)} · {j + 1}/{len(active)} · {pc}%",
                )

            media.notify = (lambda t: media_progress(0, t)) if k == "concat" else None
            skips.extend((toolname(k), str(source[p]), reason) for p, reason in skipped)
            if SPECS[k]["batch"]:
                notes.extend(batch(k, a, active, source, sel, stage, tick))
            else:
                for j, p in enumerate(active):
                    tick(j)
                    media.notify = lambda t: media_progress(j, t)
                    if link_like(p) or not p.is_file():
                        fail("源文件已变化", "Source has changed")
                    target = compatible_output_path(stage, p, k, a, j, origins.get(p))
                    tmp = area / "item"
                    tmp.mkdir()
                    try:
                        individual(k, a, p, tmp / target.name, sel, j)
                        outputs = list(tmp.iterdir())
                        if not outputs:
                            fail("未生成结果", "No output produced")
                        for result in outputs:
                            path = uniq(stage / result.name)
                            result.rename(path)
                            origins[path] = origins.get(p, p)
                    except Exception as e:
                        issues.append(f"{toolname(k)} · {source[p]} · {short_error(e)}")
                    finally:
                        shutil.rmtree(tmp, ignore_errors=True)
            media.notify = None
            if seq:
                # Keep processed files alongside the final report.
                if index and k in REPORT:
                    prevdir = area / ("step" + str(index - 1))
                    for p in prevdir.iterdir():
                        p.rename(uniq(final / p.name))
                if index + 1 == n:
                    for p in stage.iterdir():
                        p.rename(uniq(final / p.name))
                else:
                    prev = output_map(stage)
                    if len(prev) > MAX_FILES:
                        fail("中间结果超过上限", "Too many intermediate files")
                    if not prev:
                        fail(
                            "上一步没有生成可继续处理的文件。" + (" " + issues[0] if issues else ""),
                            "No input for the next action. " + (issues[0] if issues else ""),
                        )
            else:
                if n == 1:
                    for p in stage.iterdir():
                        p.rename(uniq(final / p.name))
                else:
                    stage.rename(final / (pos(index + 1) + "-" + k))
        if issues and not artifacts(final) and not any(k in ("tree", "folders") for k, _ in steps):
            raise ValueError(issues[0])
        count = len(artifacts(final))
        if skips:
            report = uniq(final / tr("跳过清单.txt", "Skipped.txt"))
            report.write_text("\n".join(" · ".join(entry) for entry in skips))
            notes.insert(0, tr("跳过", "Skipped") + f" {len(skips)} · " + report.name)
        if issues:
            report = uniq(final / tr("处理异常.txt", "Errors.txt"))
            report.write_text("\n".join(issues))
            notes.insert(0, tr("异常", "Errors") + f" {len(issues)} · " + issues[0])
        result = uniq(root / name)
        result_sig = bundle_stat(final)
        final.rename(result)
        progressFn(100, 100, tr("完成", "Done"))
        return dict(
            out=str(result),
            resultSignature=result_sig,
            generated=count,
            issues=len(issues),
            skipped=len(skips),
            msg=tr("已完成", "Finished")
            + " · "
            + str(count)
            + tr(" 个文件", " files")
            + "\n"
            + "\n".join(notes),
        )


def suggested_copies(req, sel):
    """Accept a list of plain labels, never a path or arbitrary operation."""
    if req.get("sig") != sel.sig:
        fail("来源已变化，需重新分析。", "Source changed. Please analyze again.")
    action = req.get("action")
    if action not in ["rename", "group"]:
        fail("未知操作", "Unknown operation")
    data = req.get("labels", [])
    if not isinstance(data, list) or not 1 <= len(data) == len(sel.files) <= 20:
        fail("返回项数与选择不符。", "The number of suggestions does not match your selection.")
    reserved = set()
    destinations = []
    index = {}
    for entry in data:
        if (
            not isinstance(entry, dict)
            or set(entry.keys()) != {"id", "label"}
            or type(entry.get("id")) != int
            or not isinstance(entry.get("label"), str)
        ):
            fail("返回格式无效", "Invalid suggestion")
        x = entry["id"]
        label = entry["label"].strip()
        if (
            x in index
            or not 1 <= x <= len(data)
            or not label
            or len(label) > 55
            or label != clean(label)
            or ext(Path(label)) in SKIP_PACKAGES
        ):
            fail("名称或编号无效，取消操作。", "Invalid label or ID. No files changed.")
        index[x] = label
    preview = []
    for i, p in enumerate(sel.files):
        if ext(p) not in DOC + IMAGE:
            fail("仅支持文字和图片材料", "Only images and documents are supported")
        label = index[i + 1]
        if action == "rename" and label.lower().endswith(p.suffix.lower()):
            label = label[: -len(p.suffix)]
        relative = Path(label) / p.name if action == "group" else Path(label + p.suffix)
        target = relative
        j = 2
        while same(target) in reserved:
            target = relative.with_name(relative.stem + "-" + str(j) + relative.suffix)
            j += 1
        reserved.add(same(target))
        destinations.append(target)
        preview.append(str(sel.rel[p]) + " → " + str(target))
    if req["mode"] == "suggestPreview":
        return dict(msg="\n".join(preview), count=len(data))
    root = Path(req["parent"])
    allow_root(root)
    if not root.is_dir() or link_like(root):
        fail("请选择其他输出目录", "Choose another output folder")
    with tempfile.TemporaryDirectory(prefix=".riceclick-", dir=root) as tmp:
        temp = Path(tmp)
        for i, (p, target) in enumerate(zip(sel.files, destinations)):
            progress(i, len(data), p.name)
            dest = temp / target
            if link_like(p) or temp.resolve() not in dest.resolve().parents:
                fail("无效的目标位置", "Invalid output path")
            dest.parent.mkdir(exist_ok=True)
            localcopy(p, dest)
        signature = bundle_stat(temp)
        folder = uniq(root / ("RiceClick-AI-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S")))
        temp.rename(folder)
        return dict(
            out=str(folder),
            generated=len(data),
            issues=0,
            skipped=0,
            resultSignature=signature,
            msg="\n".join(preview),
        )


def run(req):
    configure(req)
    media.probe.cache_clear()
    media.notify = None
    mode = req["mode"]
    if mode == "catalog":
        return dict(count=len(SPECS), ok=True)
    if mode == "verify":
        p = inside_path(req["out"])
        if (
            not p.name.startswith(("RiceClick-", "RiceBox-"))
            or not p.is_dir()
            or bundle_stat(p) != req.get("resultSignature")
        ):
            fail("结果已变化，不能自动移到废纸篓。", "Output changed. Automatic removal blocked.")
        return dict(ok=True)
    if mode == "validate":
        steps = cleansteps(req["steps"])
        validate_order(steps, req.get("sequence", True))
        return dict(steps=[dict(op=k, arg=a) for k, a in steps])
    if mode not in (
        "preview",
        "run",
        "sample",
        "stats",
        "reference",
        "question",
        "media",
        "meeting",
        "suggestPreview",
        "suggestCopy",
        "advice",
    ):
        fail("操作未知", "Unknown request")
    sel = Selection(req.get("paths"), req.get("logo"))
    if mode in ["suggestPreview", "suggestCopy"]:
        return suggested_copies(req, sel)
    if mode == "advice":
        tracks = []
        missing = []
        unknown = []
        specs = set()
        for p in sel.files:
            if ext(p) not in TYPES["media"]:
                continue
            try:
                t = media.probe(p)
            except Exception:
                unknown.append(p.name)
                continue
            if not t["audio"]:
                missing.append(p.name)
            if t["video"]:
                specs.add((t["width"], t["height"]))
            tracks.append(t)
        if missing:
            return dict(
                message=str(len(missing)) + tr(" 项无音轨", " missing audio") + " · " + "、".join(missing),
                suggest=["inspect", "cover"],
            )
        if unknown:
            return dict(
                message=str(len(unknown)) + tr(" 项无法读取", " unreadable") + " · " + "、".join(unknown),
                suggest=["inspect"],
            )
        if len(specs) > 1:
            return dict(message=tr("尺寸不一致", "Mixed resolutions"), suggest=["vparams", "inspect"])
        if len(tracks) == 1:
            return dict(
                message=media.describe(tracks[0]),
                suggest=["inspect", "vsize"] if tracks[0]["video"] else ["mp3", "srt"],
            )
        return dict(message="")
    if mode == "stats":
        return sel.summary()
    if mode in ("sample", "question"):
        return dict(text=context(sel), sig=sel.sig, count=len(sel.files))
    if mode == "meeting":
        if len(sel.files) != 1 or ext(sel.files[0]) not in TYPES["media"]:
            fail("请选择一份录音或视频", "Select one audio or video file")
        with tempfile.TemporaryDirectory() as d:
            prefix = Path(d) / "meeting"
            media.transcribe(sel.files[0], "auto", prefix)
            s = prefix.with_suffix(".txt").read_text().strip()
            if not s:
                fail("没有识别到人声。", "No speech recognized.")
            return dict(
                text=s[:20000]
                + (tr("…（前 20000 字）", "… (first 20,000 characters)") if len(s) > 20000 else "")
            )
    if mode == "reference":
        if len(sel.files) != 1:
            fail("请选一个参考文件", "Select one reference")
        return reference(sel.files[0])
    if mode == "media":
        if not sel.files:
            fail("请选择视频或音频", "Select a video or audio file")
        return dict(text=media.describe(media.probe(sel.files[0])))
    steps = cleansteps(req["steps"])
    seq = bool(req.get("sequence", True))
    labels, sample = preview(sel, steps, seq, mode == "preview" and req.get("render", False))
    summary = sel.summary()
    if mode == "preview":
        return {**summary, "msg": "\n".join(labels), "sample": sample}
    if req.get("sig") != sel.sig:
        fail("所选文件已变化，请重新预览", "Selection changed. Preview again.")
    return execute(sel, steps, seq, Path(req["parent"]), req.get("folderName", ""))


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, cancelled)
    try:
        reply = run(json.load(sys.stdin))
    except Cancelled:
        reply = {"error": tr("已取消", "Cancelled"), "cancelled": True}
    except Exception as error:
        reply = {"error": short_error(error)}
    print(json.dumps(reply, ensure_ascii=False))
