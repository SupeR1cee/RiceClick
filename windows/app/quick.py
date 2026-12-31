"""RiceClick's second-level menu, reached via Explorer, drag/drop or Choose files."""

from pathlib import Path

from design import (
    BLUE,
    CAT,
    TOOLS,
    col,
    divider,
    glyph,
    icon,
    label,
    rice,
    row,
)
from material import accessibility_mode, backdrop
from PySide6.QtCore import QEvent, QRectF, QSize, Qt
from PySide6.QtGui import (
    QColor,
    QCursor,
    QKeySequence,
    QPainter,
    QPainterPath,
    QShortcut,
)
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QPushButton,
)


def types(paths):
    return {Path(p).suffix.lower()[1:] for p in paths}


def suits(op, paths):
    spec = TOOLS.get(op)
    if not spec:
        return False
    if any(Path(f).is_dir() for f in paths):
        return True
    if op in ("empty", "tree"):
        return False
    return spec["kind"] == "any" or bool(types(paths).intersection(CAT["types"][spec["kind"]]))


def suggest(paths):
    f = types(paths)
    if any(Path(p).is_dir() for p in paths):
        return ["sort", "list", "dupes", "sizes"]
    if f.intersection(CAT["types"]["video"]):
        return ["inspect", "vsize", "mp3", "srt"]
    if f.intersection(CAT["types"]["audio"]):
        return ["mp3", "denoise", "srt", "norm"]
    if "pdf" in f:
        return ["merge" if len(paths) > 1 else "split", "pdfpng", "pdfsmall", "extract"]
    if f.intersection(CAT["types"]["image"]):
        return ["compress", "ocr", "cutout", "jpg" if "heic" in f else "pdfimages"]
    if f.intersection(CAT["types"]["table"]):
        return ["xlsx", "sheets", "wordpdf", "extract"]
    if f.intersection(CAT["types"]["doc"]):
        return ["wordpdf", "extract", "word", "names"]
    if "zip" in f:
        return ["unzip", "names", "sizes", "list"]
    return ["names", "list", "sort", "zip"]


def short_size(total):
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if total < 1024 or unit == "TB":
            return (str(total) if unit == "B" else f"{total:.1f}") + " " + unit
        total /= 1024


def selection_label(paths, en=False):
    has_folder = any(Path(p).is_dir() for p in paths)
    try:
        if has_folder:
            raise OSError()
        size = short_size(sum(Path(f).stat().st_size for f in paths))
    except OSError:
        size = ""
    n = len(paths)
    label = f"{n} selected" if en else f"已选 {n} 项"
    ty = types(paths)
    if len(ty) == 1 and not has_folder:
        suffix = next(iter(ty))[:9].upper()
        if suffix and suffix.isalnum():
            label += "  ·  " + suffix
    if size:
        label += "  ·  " + size
    return label


class QuickMenu(QDialog):
    def __init__(self, paths, state, parent=None, preview=False):
        super().__init__(parent, Qt.Tool | Qt.FramelessWindowHint)
        self.paths = paths
        self.result_key = None
        self.preview = preview
        self._finishing = False
        summary = selection_label(paths, state.get("language", "zh") == "en")
        self.setWindowTitle("RiceClick · " + summary)
        self.setAccessibleName(self.windowTitle())
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedWidth(350)
        self.effect = state.get("glass", True) and not accessibility_mode()
        self.bg = backdrop() if self.effect else None
        self.setStyleSheet("""
          QPushButton {background:transparent; border:0; text-align:left; border-radius:9px; padding:7px 12px; color:#192f4d; font-size:14px}
          QPushButton:hover, QPushButton:focus {background:rgba(255,255,255,205);color:#104ec1;}
          QPushButton#ask {background:rgba(255,255,255,188);border:1px solid rgba(255,255,255,230);color:#1659ce;font-weight:600}
          QPushButton#ask:hover,QPushButton#ask:focus{background:#e3efff;border-color:#7eadff}
          QPushButton#choose{color:#1456ca;font-weight:600}
          QPushButton#close {padding:0 4px}
          QPushButton:pressed{background:#daeaff;}
        """)
        en = state.get("language", "zh") == "en"
        t = lambda z, e: e if en else z
        l = col(self, 3, (17, 17, 17, 15))
        title = row(space=10, pad=(7, 3, 7, 10))
        title.addWidget(rice(40))
        box = col(space=1)
        box.addWidget(label("RiceClick", 16, True))
        box.addWidget(label(summary, 12, False, "#536882"))
        title.addLayout(box, 1)
        close = QPushButton()
        close.setAutoDefault(False)
        close.setObjectName("close")
        close.setFixedSize(26, 26)
        close.setIcon(icon("x", "#6d7e95", 15))
        close.clicked.connect(self.reject)
        close.setToolTip(t("关闭", "Close"))
        title.addWidget(close)
        l.addLayout(title)
        self.buttons = []

        def add(key, txt, sym, clr="#486283", tail=None):
            item = QPushButton("   " + txt.replace("&", "&&"))
            item.setAccessibleName(txt)
            item.setAutoDefault(False)
            item.setCursor(Qt.PointingHandCursor)
            item.setObjectName(key)
            item.setFixedHeight(42 if key == "ask" else 36)
            item.setIcon(icon(sym, clr))
            item.setIconSize(QSize(19, 19))
            item.clicked.connect(lambda _=False, v=key: self.choose(v))
            item.installEventFilter(self)
            if tail:
                u = row(item, 1, (0, 0, 11, 0))
                u.addStretch()
                q = glyph("next", "#6482ae", 14) if tail == ">" else label(tail, 12, False, "#557bb2")
                q.setAttribute(Qt.WA_TransparentForMouseEvents)
                u.addWidget(q)
            self.buttons.append(item)
            l.addWidget(item)

        add("ask", t("用一句话处理…", "Describe a task…"), "spark", BLUE, "Ctrl + ↵")
        hidden = state.get("hidden", [])
        keys = [key for key in state.get("pinned", []) if key in TOOLS and suits(key, paths)]
        if state.get("suggest", True):
            keys += suggest(paths)
        keys = [key for key in dict.fromkeys(keys) if key not in hidden][:5]
        if keys:
            l.addSpacing(2)
            header = row(pad=(11, 4, 11, 2))
            header.addWidget(label(t("常用与推荐", "Quick actions"), 12, True, "#576c89"))
            l.addLayout(header)
            for key in keys:
                spec = TOOLS[key]
                title = t(spec["zh"], spec["en"])
                title = {
                    "inspect": t("检查媒体参数和音轨", "Inspect media & audio"),
                    "mp3": t("提取或转换为 MP3", "Extract / convert MP3"),
                    "ocr": t("图片转文字", "Recognize text"),
                    "cutout": t("抠图并保存为透明 PNG", "Remove background"),
                    "vsize": t("压缩到指定大小", "Compress to target size"),
                    "srt": t("生成字幕和文字稿", "Transcript & subtitles"),
                }.get(key, title)
                if spec["hint"]:
                    title += "…"
                add(
                    key,
                    title,
                    {"ocr": "ocr", "cutout": "image", "inspect": "media", "srt": "doc"}.get(
                        key, spec["group"]
                    ),
                    {
                        "image": "#2867d6",
                        "ocr": "#7756c9",
                        "sound": "#14836e",
                        "doc": "#b94d63",
                        "media": "#9a631b",
                        "files": "#25679c",
                    }.get("ocr" if key == "ocr" else spec["group"]),
                )

        def line():
            z = row(pad=(10, 6, 10, 6))
            d = divider()
            d.setStyleSheet("background:rgba(70,104,145,38);border:0")
            z.addWidget(d)
            l.addLayout(z)

        line()
        add("choose", t("更多处理工具", "All available actions"), "grid", BLUE, ">")
        add("recipes", t("常用动作", "Recipes"), "stack", tail=">")
        add("ai", t("问问 AI…", "Ask AI…"), "model", tail=">")
        line()
        add("settings", t("设置…", "Settings…"), "settings")
        self.hot = QShortcut(QKeySequence("Ctrl+Return"), self)
        self.hot.activated.connect(lambda: self.choose("ask"))
        self.setFixedHeight(l.sizeHint().height())
        self.buttons[0].setFocus()

    def choose(self, key):
        self.result_key = key
        self.accept()

    def eventFilter(self, w, e):
        if e.type() == QEvent.KeyPress:
            if e.key() in (Qt.Key_Down, Qt.Key_Up):
                i = self.buttons.index(w)
                self.buttons[(i + (1 if e.key() == Qt.Key_Down else -1)) % len(self.buttons)].setFocus()
                return True
            if e.key() in (Qt.Key_Return, Qt.Key_Enter) and e.modifiers() == Qt.NoModifier:
                w.click()
                return True
        return super().eventFilter(w, e)

    def done(self, result):
        # Hiding a tool window can synchronously emit WindowDeactivate before
        # isVisible changes. Do not replace an accepted choice with Rejected.
        self._finishing = True
        try:
            super().done(result)
        finally:
            self._finishing = False

    def event(self, e):
        if (
            e.type() == QEvent.WindowDeactivate
            and self.isVisible()
            and not self.preview
            and not self._finishing
        ):
            self.reject()
        return super().event(e)

    def showEvent(self, e):
        super().showEvent(e)
        pt = QCursor.pos()
        screen = QApplication.screenAt(pt) or QApplication.primaryScreen()
        bounds = screen.availableGeometry()
        self.move(
            max(bounds.left(), min(pt.x() - 17, bounds.right() - self.width() + 1)),
            max(bounds.top(), min(pt.y() - 14, bounds.bottom() - self.height() + 1)),
        )

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        rect = QRectF(self.rect()).adjusted(7, 6, -7, -8)
        for j in range(6, 0, -1):
            p.setPen(QColor(26, 58, 110, 4 + (6 - j) * 3))
            p.drawRoundedRect(rect.adjusted(-j, 1 - j, j, j + 2), 18 + j, 18 + j)
        shape = QPainterPath()
        shape.addRoundedRect(rect, 18, 18)
        p.setClipPath(shape)
        if self.effect:
            p.setOpacity(0.93)
            p.drawImage(rect, self.bg, QRectF(204, 0, 273, 370))
            p.setOpacity(1)
        p.fillRect(rect, QColor(252, 254, 255, 137 if self.effect else 255))
        p.setPen(QColor(255, 255, 255, 233))
        p.drawPath(shape)
        p.end()
