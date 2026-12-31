"""Shared Qt interface. Windows shell integration is only enabled on Windows."""

from design import (
    BLUE,
    GROUPS,
    MASCOT,
    PAGES,
    TOOLS,
    Tile,
    button,
    col,
    divider,
    glyph,
    icon,
    label,
    panel,
    rice,
    row,
    scroll,
    tip,
)
from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QFileDialog, QGridLayout, QLineEdit, QWidget

QUICK = [
    ("compress", "image", "图片压缩", "设置文件大小上限", "Compress images", "Set a size limit"),
    ("ocr", "ocr", "图片转文字", "识别中英文内容", "Recognize text", "Chinese & English"),
    ("mp3", "sound", "转为 MP3", "从视频或音频提取", "Convert to MP3", "From video or audio"),
    ("inspect", "media", "视频检查", "查看音轨和分辨率", "Inspect video", "Tracks & resolution"),
    ("merge", "doc", "合并 PDF", "多份文档合成一份", "Merge PDFs", "Combine documents"),
    ("names", "files", "批量改名", "按规则自动编号", "Rename files", "Number a batch"),
]
from design import LanguageSwitch
from material import MaterialWindow
from updates import VERSION


class Window(MaterialWindow):
    def __init__(self, state, locale=None):
        super().__init__()
        self.state = state
        self.en = (locale or state.get("language", "zh")) == "en"
        self.index = 0
        self.setWindowTitle("RiceClick  ·  " + self.tr2("米粒右键", "File tools"))
        self.setObjectName("main")
        self.setWindowIcon(QIcon(str(MASCOT)))
        self.setMinimumSize(884, 604)
        self.resize(1010, 698)
        self.init_material()
        self.setAcceptDrops(True)
        self.shell = row(self, 0)
        self.main = None
        self.rebuild()

    def tr2(self, zh, en):
        return en if self.en else zh

    def rebuild(self):
        t = self.tr2
        while self.shell.count():
            o = self.shell.takeAt(0).widget()
            o.hide()
            o.deleteLater()
        self.main = None
        self.nav = []
        side = panel("side")
        side.setFixedWidth(208)
        sl = col(side, 5, (14, 25, 14, 20))
        brand = row(space=9, pad=(6, 0, 0, 21))
        brand.addWidget(rice(49))
        w = col(space=1)
        w.addWidget(label("RiceClick", 21, True))
        self.brand_hint = label(t("米粒右键", "File tools"), 12, False, "#647690")
        w.addWidget(self.brand_hint)
        brand.addLayout(w)
        brand.addStretch()
        sl.addLayout(brand)
        for i, (sym, zh, en) in enumerate(PAGES):
            if i == 4:
                sl.addSpacing(13)
                sl.addWidget(divider())
                sl.addSpacing(13)
            b = button("   " + t(zh, en), lambda i=i: self.go(i), "nav", sym)
            b.setFixedHeight(43)
            b.setCheckable(True)
            b.setIconSize(QSize(19, 19))
            sl.addWidget(b)
            self.nav.append(b)
        sl.addStretch()
        self.language = LanguageSwitch(self.en)
        self.language.changed.connect(self.switch)
        sl.addWidget(self.language)
        self.shell.addWidget(side)
        self.go(self.index)

    def switch(self, n):
        self.en = bool(n)
        self.state["language"] = "en" if self.en else "zh"
        self.save()
        self.language.moveTo(int(self.en), notify=False)
        self.brand_hint.setText(self.tr2("米粒右键", "File tools"))
        self.setWindowTitle("RiceClick  ·  " + self.tr2("米粒右键", "File tools"))
        for i, (sym, z, e) in enumerate(PAGES):
            self.nav[i].setText("   " + self.tr2(z, e))
        self.go(self.index)

    def save(self):
        if hasattr(self.state, "save"):
            self.state.save()

    def go(self, i):
        self.index = i
        for j, b in enumerate(self.nav):
            b.setChecked(i == j)
            b.setIcon(icon(PAGES[j][0], BLUE if i == j else "#4b607c"))
        if self.main:
            self.shell.removeWidget(self.main)
            self.main.hide()
            self.main.deleteLater()
        t = self.tr2
        frame = QWidget()
        frame.setObjectName("surface")
        lay = col(frame, 16, (32, 23, 32, 22))
        h = row()
        h.addWidget(label(t(*PAGES[i][1:]), 25, True))
        h.addStretch()
        if i == 0:
            h.addWidget(glyph("shield", "#16826D", 17))
            h.addWidget(label(t("本机处理优先", "Local processing first"), 13, False, "#3b6c68"))
        lay.addLayout(h)
        if i == 0:
            self.home(lay)
        elif i == 1:
            self.alltools(lay)
        else:
            self.settings_page(i, lay)
        self.main = scroll(frame)
        self.shell.addWidget(self.main, 1)

    def home(self, lay):
        t = self.tr2
        hero = panel("hero")
        hero.setMinimumHeight(197)
        hero.setMaximumHeight(221)
        l = row(hero, 12, (28, 18, 28, 18))
        detail = col(space=8)
        detail.addStretch()
        detail.addWidget(label(t("把文件拖到这里", "Drop your files here"), 24, True, "#163762"))
        detail.addWidget(
            label(
                t("图片、音视频、文档，或整个文件夹", "Images, media, documents or a folder"),
                14,
                False,
                "#566f95",
            )
        )
        detail.addSpacing(9)
        buttons = row(space=11)
        buttons.addWidget(button(t("选择文件", "Choose files"), lambda: self.pick(), "primary", "plus"))
        buttons.addWidget(button(t("选择文件夹", "Folder"), lambda: self.pick(folder=True), "", "folder"))
        buttons.addStretch()
        detail.addLayout(buttons)
        detail.addStretch()
        l.addLayout(detail, 1)
        l.addWidget(rice(148), 0, Qt.AlignVCenter)
        l.addSpacing(12)
        lay.addWidget(hero, 2)
        h = row()
        h.addWidget(label(t("常用工具", "Quick tools"), 18, True))
        h.addStretch()
        h.addWidget(
            button(t(f"全部 {len(TOOLS)} 项  ›", f"All {len(TOOLS)} tools  ›"), lambda: self.go(1), "link")
        )
        lay.addLayout(h)
        g = QGridLayout()
        g.setSpacing(12)
        for j, (op, k, n, d, e, ed) in enumerate(QUICK):
            g.addWidget(Tile(k, t(n, e), t(d, ed), lambda op=op: self.pick(op)), j // 3, j % 3)
            g.setColumnStretch(j % 3, 1)
        lay.addLayout(g, 2)
        lay.addSpacing(1)
        footer = panel("panel")
        l = row(footer, 13, (18, 13, 18, 13))
        l.addWidget(glyph("spark", BLUE, 26))
        w = col(space=4)
        w.addWidget(label(t("用一句话处理", "Describe a task"), 16, True))
        w.addWidget(
            tip(
                t(
                    "例如，把图片压到 500 KB，再生成文件清单。",
                    "Try “Compress to 500 KB, create a file list”.",
                )
            )
        )
        l.addLayout(w, 1)
        l.addWidget(button(t("选文件开始", "Get started"), lambda: self.pick("ask"), "link", "next"))
        lay.addWidget(footer)
        lay.addStretch(1)
        f = row()
        f.addWidget(label(t("结果另存，保留原文件。", "Results are saved separately."), 12, False, "#647994"))
        f.addStretch()
        f.addWidget(label(t("Windows 版 · ", "Windows · ") + VERSION, 12, False, "#647994"))
        lay.addLayout(f)

    def alltools(self, lay):
        t = self.tr2
        search = QLineEdit()
        search.setPlaceholderText(t("搜索工具，例如「字幕」「改名」", "Find a tool by name"))
        lay.addWidget(search)
        rows = []
        for key, names in GROUPS.items():
            title = label(t(*names), 16, True)
            lay.addWidget(title)
            group = []
            for tool in TOOLS.values():
                if tool["group"] != key:
                    continue
                b = button("  " + t(tool["zh"], tool["en"]), lambda op=tool["op"]: self.pick(op), "nav", key)
                b.setIcon(icon(key))
                lay.addWidget(b)
                group.append((b, (tool["zh"] + " " + tool["en"] + " " + tool["op"]).lower()))
            rows.append((title, group))

        def find(s):
            for title, group in rows:
                visible = False
                for b, text in group:
                    show = s.strip().lower() in text
                    b.setVisible(show)
                    visible |= show
                title.setVisible(visible)

        search.textChanged.connect(find)
        lay.addStretch()

    def pick(self, op=None, folder=False):
        if folder or op in ("empty", "tree"):
            f = QFileDialog.getExistingDirectory(self, self.tr2("选择文件夹", "Choose folder"))
            files = [f] if f else []
        else:
            files = QFileDialog.getOpenFileNames(self, self.tr2("选择文件", "Choose files"))[0]
        if files:
            self.handle(files, op)

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls() and all(u.isLocalFile() for u in e.mimeData().urls()):
            e.acceptProposedAction()

    def dropEvent(self, e):
        files = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        if files:
            e.acceptProposedAction()
            self.handle(files, None)
