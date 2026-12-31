"""Limited local data handlers. Office export uses values only. No formula execution."""

import csv
import difflib
import io
import itertools
import re
import shutil
import stat
import tempfile
import zipfile
from pathlib import Path

from catalog import IMAGE, PLAIN, TABLE
from common import (
    MAX_FILES,
    MAX_PAGES,
    PORTABLE,
    SKIP_PACKAGES,
    clean,
    cmd,
    ext,
    fail,
    invalid_windows_name,
    native,
    parts,
    pos,
    same,
    tr,
    uniq,
)


def readable(p):
    if p.stat().st_size > 80 * 1024**2:
        fail("文档大于 80 MB，请先拆分", "Document exceeds 80 MB. Split before processing.")
    if ext(p) in ("docx", "xlsx"):
        with zipfile.ZipFile(p) as z:
            entries = z.infolist()
            if len(entries) > 15000 or sum(i.file_size for i in entries) > 180 * 1024**2:
                fail("文档展开后过大", "Document too large after decompression")
            if any(i.filename.lower().endswith("vbaproject.bin") for i in entries):
                fail("不处理含宏的文件", "Files with embedded macros are unsupported")


def readtxt(p):
    readable(p)
    for enc in ["utf-8-sig", "utf-16", "gb18030"]:
        try:
            return p.read_text(encoding=enc)
        except UnicodeError:
            pass
    fail("无法读取文字编码", "Unsupported character encoding")


def rows(p):
    readable(p)
    if ext(p) == "xlsx":
        import openpyxl

        book = openpyxl.load_workbook(p, read_only=True, data_only=True, keep_links=False)
        try:
            for ws in book:
                if (ws.max_column or 0) > 1000 or (ws.max_row or 0) > 200000:
                    fail("表格过大", "Spreadsheet too large")
                for line in ws.iter_rows(values_only=True):
                    yield ws.title, list(line)
        finally:
            book.close()
    else:
        for row in csv.reader(io.StringIO(readtxt(p)), delimiter="\t" if ext(p) == "tsv" else ","):
            yield tr("表1", "Sheet 1"), row


def body(p):
    e = ext(p)
    if e in IMAGE:
        return "\n".join(x["text"] for x in native(p, "ocr")["items"])
    readable(p)
    if e == "pdf":
        return native(p, "pdf")["text"]
    if e == "docx":
        import docx

        doc = docx.Document(p)
        return "\n".join(
            [x.text for x in doc.paragraphs]
            + ["\t".join(c.text for c in r.cells) for table in doc.tables for r in table.rows]
        )
    if e in TABLE:
        text = []
        size = 0
        for _, r in itertools.islice(rows(p), 50000):
            s = "\t".join(str(v) if v is not None else "" for v in r)
            text.append(s)
            size += len(s)
            if size > 2000000:
                fail("表格文本过长，请先拆分", "Table text too long. Split the file first.")
        return "\n".join(text)
    if PORTABLE and e in ("doc", "rtf"):
        if e == "doc":
            fail("请先把旧版 .doc 另存为 .docx。", "Save legacy .doc as .docx first.")
        from striprtf.striprtf import rtf_to_text

        return rtf_to_text(p.read_bytes().decode("latin1"), errors="replace")
    if e in ["doc", "rtf"]:
        return cmd(["/usr/bin/textutil", "-convert", "txt", "-format", e, "-stdout", p]).decode("utf-8")
    if e not in PLAIN:
        fail("不支持提取此格式的文字", "Text extraction is unavailable for this format")
    return readtxt(p)


def check_text(p):
    value = body(p)
    if not value.strip():
        fail("没有文字，扫描件请先转图片再做 OCR", "No embedded text. For scans use PDF to images and OCR.")
    return value


def excel(dst, header, data):
    import openpyxl
    from openpyxl.cell import WriteOnlyCell
    from openpyxl.styles import Font, PatternFill

    wb = openpyxl.Workbook(write_only=True)
    ws = wb.create_sheet("RiceClick")
    ws.freeze_panes = "B2"
    for i in range(max(8, len(header))):
        ws.column_dimensions[openpyxl.utils.get_column_letter(i + 1)].width = 26

    def write(line, head=False):
        if len(line) > 1024:
            fail("超过 1024 列，请拆分", "More than 1,024 columns")
        cells = []
        for val in line:
            if isinstance(val, str):
                if len(val) > 32767:
                    fail("单元格文字过长", "Too much text in one cell")
                val = re.sub("[\x00-\x08\x0b-\x0c\x0e-\x1f]", "", val)
            cell = WriteOnlyCell(ws, value=val)
            if isinstance(val, str):
                cell.data_type = "s"
            if head:
                cell.font = Font(bold=True, color="FFFFFF")
                cell.fill = PatternFill("solid", fgColor="174D94")
            cells.append(cell)
        ws.append(cells)

    write(header, True)
    for i, r in enumerate(data):
        if i >= 200000:
            fail("超过 20 万行，请先拆分", "Over 200,000 rows. Split them first.")
        write(r)
    wb.save(dst)


def splitbook(p, n, base):
    index = 0
    for title, group in itertools.groupby(rows(p), key=lambda v: v[0]):
        header = next(group)[1]
        iterator = (line for _, line in group)
        while True:
            index += 1
            if index > 1000:
                fail("拆分超过 1000 个文件", "Split would produce over 1,000 files")
            out = uniq(base.parent / (clean(base.stem + "-" + pos(index) + "-" + title) + ".xlsx"))
            excel(out, header, itertools.islice(iterator, n) if n else iterator)
            if not n:
                break
            peek = next(iterator, None)
            if peek is None:
                break
            iterator = itertools.chain([peek], iterator)
    if index == 0:
        fail("空表格", "No table data")


def textword(text, path):
    import docx

    doc = docx.Document()
    for part in text.splitlines():
        doc.add_paragraph(re.sub(r"[\x00-\x08\x0b-\x1f]", "", part))
    doc.save(path)


def changeformat(p, a, out):
    import docx
    from docx.oxml.ns import qn

    readable(p)
    doc = docx.Document(p)
    family, pt, height = parts(a, 3)

    def apply(par):
        if par.style and par.style.name.startswith(("Heading", "Title")):
            return
        par.paragraph_format.line_spacing = float(height)
        for r in par.runs:
            r.font.name = family
            r.font.size = docx.shared.Pt(float(pt))
            r._element.rPr.rFonts.set(qn("w:eastAsia"), family)

    for par in doc.paragraphs:
        apply(par)
    for table in doc.tables:
        for row in table.rows:
            for c in row.cells:
                for par in c.paragraphs:
                    apply(par)
    doc.save(out)


def blank(dst):
    if ext(dst) == "docx":
        import docx

        docx.Document().save(dst)
    elif ext(dst) == "xlsx":
        import openpyxl

        openpyxl.Workbook().save(dst)
    else:
        dst.write_text("")


def compare(files, out):
    if len(files) != 2:
        fail("对比需要两份文档", "Select two documents to compare")
    a, b = [check_text(p) for p in files]
    if max(len(a), len(b)) > 600000:
        fail("每份文档最多对比 60 万字符", "Compare up to 600,000 characters per document")
    diffs = list(
        difflib.unified_diff(a.splitlines(), b.splitlines(), files[0].name, files[1].name, lineterm="")
    )
    out.write_text("\n".join(diffs) or tr("提取的正文一致", "Extracted text matches"))


def combine_pdf(files, out):
    import pypdf

    writer = pypdf.PdfWriter()
    for p in files:
        readable(p)
        reader = pypdf.PdfReader(p)
        if reader.is_encrypted:
            fail("无法合并加密 PDF", "Encrypted PDFs cannot be merged")
        if len(reader.pages) + len(writer.pages) > MAX_PAGES:
            fail("最多合并 500 页", "Merge up to 500 pages")
        writer.append(reader)
    writer.write(str(out))
    writer.close()


def pdf_pictures(files, out):
    from photos import load

    imgs = []
    for p in files:
        im = load(p, True)
        im.thumbnail((2600, 2600))
        imgs.append(im)
        if sum(i.width * i.height for i in imgs) > 85000000:
            fail("请分批合成 PDF", "Too many pixels. Split into batches.")
    imgs[0].save(out, save_all=True, append_images=imgs[1:], resolution=150)


def rerender(k, a, p, dst):
    import pypdf

    readable(p)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        native(p, "pages", tmp, a, timeout=360)
        imgs = sorted(tmp.glob("*.png"))
        if not imgs:
            fail("空 PDF", "Empty PDF")
        if k == "pdfpng":
            for i, im in enumerate(imgs):
                shutil.move(im, uniq(dst.parent / (dst.stem + "-" + pos(i + 1) + ".png")))
        else:
            writer = pypdf.PdfWriter()
            from photos import load

            for i, im in enumerate(imgs):
                mem = io.BytesIO()
                load(im, True).save(mem, format="PDF", quality=68, resolution=150)
                mem.seek(0)
                writer.append(mem)
            writer.write(str(dst))
            writer.close()


def doc_action(k, a, p, dst):
    if k == "extract":
        dst.write_text(check_text(p))
    elif k == "word":
        textword(check_text(p), dst)
    elif k == "wordpdf":
        with tempfile.TemporaryDirectory() as d:
            txt = Path(d) / "document.txt"
            txt.write_text(check_text(p))
            native(txt, "textpdf", dst)
    elif k == "format":
        changeformat(p, a, dst)
    elif k == "sheets":
        splitbook(p, int(a), dst)
    elif k == "split":
        import pypdf

        readable(p)
        reader = pypdf.PdfReader(p)
        if len(reader.pages) > MAX_PAGES:
            fail("拆分 PDF 最多 500 页", "Up to 500 pages per PDF")
        for j, page in enumerate(reader.pages):
            w = pypdf.PdfWriter()
            w.add_page(page)
            w.write(str(uniq(dst.parent / (dst.stem + "-" + pos(j + 1) + ".pdf"))))
            w.close()
    elif k in ("pdfsmall", "pdfpng"):
        rerender(k, a, p, dst)
    else:
        fail("未知文档操作", "Unknown document action")


def unpack(p, dest):
    # Archives never set permissions or create links. Refuse special paths before writing.
    with zipfile.ZipFile(p) as z:
        records = z.infolist()
        if len(records) > MAX_FILES or sum(it.file_size for it in records) > 2 * 1024**3:
            fail("压缩包太大", "Archive exceeds extraction limits")
        seen = set()
        pairs = []
        for it in records:
            if it.filename.startswith("__MACOSX/"):
                continue
            rel = Path(it.filename)
            if (
                not rel.parts
                or rel.is_absolute()
                or rel.drive
                or rel.root
                or (PORTABLE and any(invalid_windows_name(part) for part in rel.parts))
                or ".." in rel.parts
                or any(
                    part.startswith(".") and part not in (".DS_Store",) or ext(Path(part)) in SKIP_PACKAGES
                    for part in rel.parts
                )
                or ":" in it.filename
                or "\\" in it.filename
                or stat.S_ISLNK(it.external_attr >> 16)
                or it.flag_bits & 1
            ):
                fail(
                    "压缩包包含链接、隐藏项、应用、异常路径或加密文件",
                    "Archive contains links, hidden items, applications, unsafe paths or encrypted entries",
                )
            if rel.name == ".DS_Store":
                continue
            if same(rel) in seen:
                fail("ZIP 中有重名文件", "Duplicate archive entry")
            seen.add(same(rel))
            pairs.append((it, dest / rel))
        if not pairs:
            fail("压缩包为空", "Empty archive")
        dest.mkdir()
        for it, path in pairs:
            if it.is_dir():
                path.mkdir(parents=True, exist_ok=True)
            else:
                path.parent.mkdir(exist_ok=True, parents=True)
                with z.open(it) as a, path.open("xb") as b:
                    shutil.copyfileobj(a, b, 128 * 1024)
