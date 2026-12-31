import datetime
import hashlib
import os
import re
import shutil
import zipfile
from collections import Counter

from catalog import DOC
from common import clean, ext, fail, fmt_size, parts, pos, same, scheme, tr, uniq
from documents import blank, check_text, excel
from photos import similar, stamp_for


def named(k, a, p, i, origin=None):
    if k == "names":
        date = "{date}"
        if origin or p.is_absolute():
            date = datetime.datetime.fromtimestamp((origin or p).stat().st_mtime).strftime("%Y%m%d")
        s = a
        pattern = r"\{n:(\d{1,8})\}"
        counter = re.search(pattern, s)
        if counter:
            start = counter[1]
            s = re.sub(pattern, str(int(start) + i).zfill(len(start)), s)
        elif not re.search(r"\{(?:n|name|date|shot|编号|日期|原名|拍摄日期)\}", s):
            s += "_{n}"
        keys = {
            "n": pos(i + 1),
            "编号": pos(i + 1),
            "date": date,
            "日期": date,
            "name": p.stem,
            "原名": p.stem,
        }
        if "{shot}" in s or "{拍摄日期}" in s:
            keys["shot"] = keys["拍摄日期"] = (
                stamp_for(origin or p) if origin or p.is_absolute() else "{shot}"
            )
        return clean(re.sub(r"\{([^}]+)\}", lambda m: keys.get(m[1], m[0]), s)) + p.suffix
    if k == "replace":
        before, after = parts(a, 2)
        return clean(p.stem.replace(before, after)) + p.suffix
    if k == "extension":
        return clean(p.stem) + "." + a
    raise ValueError(k)


def kind(p):
    return {
        "image": tr("图片", "Images"),
        "audio": tr("音频", "Audio"),
        "video": tr("视频", "Videos"),
        "pdf": "PDF",
        "table": tr("表格", "Spreadsheets"),
        "doc": tr("文档", "Documents"),
        "zip": tr("压缩包", "Archives"),
        "protected": tr("平台文件", "Platform files"),
    }.get(scheme(p), tr("其他", "Other"))


def duplicate_groups(files, tick):
    sizes = {}
    digests = {}
    for p in files:
        sizes.setdefault(p.stat().st_size, []).append(p)
    for i, p in enumerate(files):
        tick(i)
        if len(sizes[p.stat().st_size]) < 2:
            continue
        h = hashlib.sha256()
        with p.open("rb") as r:
            for chunk in iter(lambda: r.read(1024 * 1024), b""):
                h.update(chunk)
        digests.setdefault(h.hexdigest(), []).append(p)
    return [ps for ps in digests.values() if len(ps) > 1]


def localcopy(p, out):
    if p.is_symlink() or not p.is_file():
        fail("来源已变化", "File changed")
    with p.open("rb") as f, out.open("xb") as g:
        shutil.copyfileobj(f, g, 1024 * 1024)
    os.utime(out, ns=(p.stat().st_atime_ns, p.stat().st_mtime_ns))


def create_zip(files, rel, dst, tick):
    used = set()
    with zipfile.ZipFile(dst, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=4) as z:
        for i, p in enumerate(files):
            tick(i)
            if p.is_symlink():
                fail("跳过链接", "Links are not allowed")
            name = rel[p]
            if name.is_absolute() or ".." in name.parts or same(name) in used:
                fail("压缩路径冲突", "Archive path conflict")
            used.add(same(name))
            z.write(p, str(name))


def group_action(k, a, files, rel, sel, dest, tick):
    notes = []
    results = []

    def fname(n, e="txt"):
        return dest / (n + "." + e)

    if k == "new":
        blank(dest / a)
    elif k == "folders":
        for part in a.split(","):
            uniq(dest / part).mkdir()
    elif k == "zip":
        create_zip(files, rel, fname(tr("打包", "Archive"), "zip"), tick)
    elif k == "tree":
        for p, r in sel.dirs:
            (dest / r).mkdir(parents=True, exist_ok=True)
        if len(sel.dirs) == 1 and not list(dest.iterdir()):
            (dest / clean(sel.roots[0].name)).mkdir()
    elif k == "empty":
        results = [str(path) for path in sel.empty]
        fname(tr("空文件夹", "Empty folders")).write_text(
            "\n".join(results) or tr("没有空文件夹", "No empty folders")
        )
        notes.append(tr("空文件夹", "Empty folders") + ": " + str(len(results)))
    elif k in ("sort", "months"):
        for i, p in enumerate(files):
            tick(i)
            folder = dest / (
                kind(p)
                if k == "sort"
                else datetime.datetime.fromtimestamp(p.stat().st_mtime).strftime("%Y-%m")
            )
            folder.mkdir(exist_ok=True)
            localcopy(p, uniq(folder / p.name))
    elif k == "list":

        def contents():
            for i, p in enumerate(files):
                tick(i)
                st = p.stat()
                yield [
                    p.name,
                    kind(p),
                    st.st_size,
                    datetime.datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds"),
                    str(rel[p]),
                ]

        excel(
            fname(tr("文件清单", "Inventory"), "xlsx"),
            [
                tr("名称", "Name"),
                tr("类型", "Type"),
                tr("字节", "Bytes"),
                tr("修改时间", "Modified"),
                tr("相对路径", "Relative path"),
            ],
            contents(),
        )
    elif k == "dupes":
        matches = duplicate_groups(files, tick)
        report = tr(
            "共 %d 组完全相同的文件，未删除原件。", "%d groups of identical files. Originals kept."
        ) % len(matches)
        fname(tr("重复清单", "Duplicates")).write_text(
            report + "\n\n" + "\n\n".join("\n".join(str(rel[p]) for p in ps) for ps in matches)
        )
        notes.append(report)
    elif k == "similar":
        matches, rejected = similar(files, None, tick)
        excel(
            fname(tr("相似图片", "Similar images"), "xlsx"),
            ["A", "B", tr("差异值 0–6，越小越相似", "Difference 0–6; lower is closer")],
            (
                [str(rel[files[i]]), str(rel[files[j]]), delta]
                for i, j, delta in sorted(matches, key=lambda x: x[-1])
            ),
        )
        notes.append(tr("疑似相似的图片对", "Candidate pairs") + ": " + str(len(matches)))
        if rejected:
            notes.append(tr("无法读取", "Unreadable") + ": " + ", ".join(rejected[:6]))
    elif k == "sizes":
        data = sorted(files, key=lambda p: -p.stat().st_size)
        bytype = Counter()
        for f in data:
            bytype[kind(f)] += f.stat().st_size
        results = [f"{cat}   {fmt_size(amount)}" for cat, amount in bytype.most_common()]
        notes += results[:4]
        results += [""] + [fmt_size(p.stat().st_size) + "   " + str(rel[p]) for p in data]
        fname(tr("空间占用", "Storage")).write_text("\n".join(results))
    elif k == "find":
        rejected = []
        for i, p in enumerate(files):
            tick(i)
            if a.casefold() in p.name.casefold():
                results.append(str(rel[p]))
                continue
            if ext(p) in DOC:
                try:
                    t = check_text(p)
                    m = re.search(re.escape(a), t, re.I)
                    if m:
                        results.append(str(rel[p]) + "\n" + t[max(0, m.start() - 35) : m.end() + 65])
                except Exception:
                    rejected.append(str(rel[p]))
        report = "\n\n".join(results) or tr("无匹配项", "No matches")
        if rejected:
            report += "\n\n" + tr("无法提取正文", "Text unavailable") + "\n" + "\n".join(rejected)
        fname(tr("搜索结果", "Search results")).write_text(report)
        notes.append(tr("匹配文件数", "Matching files") + ": " + str(len(results)))
    else:
        fail("未知批量操作", "Unknown batch action")
    return notes
