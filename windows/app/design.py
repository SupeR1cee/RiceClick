"""Shared widgets for the desktop client. All icons are drawn using a 24-unit grid."""

import json
import os
from pathlib import Path

from PySide6.QtCore import QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListView,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

HERE = Path(__file__).resolve().parent
DEV = not (HERE / "catalog.json").is_file()
RES = HERE.parents[1] / "src" if DEV else HERE
MASCOT = RES / "assets/Mascot.png"
CAT = json.loads((RES / "catalog.json").read_text("utf-8"))
TOOLS = {t["op"]: t for t in CAT["tools"]}
GROUPS = {
    "image": ("图片与截图", "Images"),
    "media": ("视频与字幕", "Video"),
    "sound": ("音频", "Audio"),
    "doc": ("PDF 与办公", "Documents"),
    "files": ("文件整理", "Files"),
}
PAGES = [
    ("home", "工作台", "Home"),
    ("grid", "全部工具", "All tools"),
    ("stack", "常用动作", "Recipes"),
    ("history", "处理历史", "History"),
    ("mouse", "右键菜单", "Explorer menu"),
    ("model", "模型与密钥", "Models && keys"),
    ("settings", "通用设置", "Settings"),
    ("info", "关于与更新", "About && updates"),
]
ICONS = {
    "home": "M3 10 12 3 21 10V20Q21 21 20 21H15V14H9V21H4Q3 21 3 20Z",
    "grid": "M3 3H10V10H3Z M14 3H21V10H14Z M3 14H10V21H3Z M14 14H21V21H14Z",
    "stack": "M2 7 12 2 22 7 12 12Z M2 12 12 17 22 12M2 17 12 22 22 17",
    "history": "M3 4V10H9M4 9A9 9 0 1 1 4 16 M12 7V12L16 14",
    "mouse": "M4 3 21 10 14 13 11 20Z M14 14 20 20",
    "model": "M15 9H20V20H4V9H15 M12 9V5M10 3H14V5H10Z M9 13V15 M15 13V15 M2 13V16 M22 13V16",
    "settings": "M3 6H7M11 6H21M7 4H11V8H7Z M3 12H13M17 12H21M13 10H17V14H13Z M3 18H6M10 18H21M6 16H10V20H6Z",
    "info": "M21 12A9 9 0 1 1 3 12A9 9 0 1 1 21 12 M12 11V17 M12 7V7.3",
    "plus": "M4 12H20 M12 4V20",
    "folder": "M2 6Q2 4 4 4H9L11 7H20Q22 7 22 9V18Q22 20 20 20H4Q2 20 2 18Z",
    "next": "M9 5 16 12 9 19",
    "back": "M15 5 8 12 15 19",
    "image": "M3 5Q3 3 5 3H19Q21 3 21 5V19Q21 21 19 21H5Q3 21 3 19Z M3 17 8 12 13 17 16 14 21 19 M17 8A2 2 0 1 1 13 8A2 2 0 0 1 17 8",
    "ocr": "M3 8V4H8 M16 4H21V8 M21 16V20H16 M8 20H3V16 M8 9V8H16V9M12 8V16M10 16H14",
    "sound": "M3 10V14M7 6V18M12 3V21M17 7V17M21 10V14",
    "media": "M2 6Q2 4 4 4H20Q22 4 22 6V18Q22 20 20 20H4Q2 20 2 18ZM10 8 16 12 10 16Z",
    "doc": "M5 2H14L20 8V22H5ZM14 2V8H20 M8 13H16 M8 17H14",
    "files": "M3 5H17M3 11H11M3 17H9 M12 19 13 15 19 9 22 12 16 18Z",
    "globe": "M21 12A9 9 0 1 1 3 12A9 9 0 1 1 21 12 M3 12H21 M12 3Q4 12 12 21Q20 12 12 3",
    "shield": "M12 2 21 6V12Q20 18 12 22Q4 18 3 12V6Z M8 12 11 15 16 9",
    "spark": "M10 3Q10 12 2 13Q10 14 10 22Q11 14 19 13Q11 12 10 3M19 2V8M16 5H22",
    "star": "M12 2 15 8 22 9 17 14 18 21 12 18 6 21 7 14 2 9 9 8Z",
    "check": "M4 12 9 17 20 6",
    "x": "M6 6 18 18M6 18 18 6",
}
BLUE = "#175BE0"
COLORS = {
    "image": ("#2767E6", "#EAF2FF"),
    "ocr": ("#7453CF", "#F2EDFF"),
    "media": ("#B6671D", "#FFF2E0"),
    "sound": ("#168573", "#E1F7F1"),
    "doc": ("#D95456", "#FFEFEF"),
    "files": ("#287EBA", "#E7F6FE"),
}


def icon(key, color="#42546F", size=20):
    x = ICONS[key]
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24"><path d="{x}" fill="none" stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>'
    pix = QPixmap(size * 2, size * 2)
    pix.fill(Qt.transparent)
    painter = QPainter(pix)
    QSvgRenderer(svg.encode()).render(painter)
    painter.end()
    pix.setDevicePixelRatio(2)
    return QIcon(pix)


def glyph(name, color="#43536D", size=18):
    q = QLabel()
    q.setFixedSize(size, size)
    q.setPixmap(icon(name, color, size).pixmap(QSize(size, size), 2.0))
    return q


def rice(size):
    q = QLabel()
    q.setFixedSize(size, size)
    pix = QPixmap(str(MASCOT)).scaled(size * 2, size * 2, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    pix.setDevicePixelRatio(2)
    q.setPixmap(pix)
    return q


def layout(direction, parent=None, space=10, pad=0):
    l = direction(parent)
    l.setSpacing(space)
    l.setContentsMargins(*((pad,) * 4 if isinstance(pad, int) else pad))
    return l


def row(parent=None, space=10, pad=0):
    return layout(QHBoxLayout, parent, space, pad)


def col(parent=None, space=10, pad=0):
    return layout(QVBoxLayout, parent, space, pad)


def label(text, sz=14, bold=False, color="#1B2C47", wrap=False):
    a = QLabel(text)
    a.setTextFormat(Qt.PlainText)
    a.setWordWrap(wrap)
    a.setStyleSheet(
        f"font-size:{sz}px;font-weight:{650 if bold else 400};color:{color};border:none;background:transparent;"
    )
    return a


def tip(text):
    return label(text, 13, False, "#657692", True)


def panel(kind="panel"):
    f = QFrame()
    f.setObjectName(kind)
    return f


def button(text, fn, kind="", symbol=None):
    b = QPushButton(text)
    b.setObjectName(kind)
    b.setCursor(Qt.PointingHandCursor)
    b.setMinimumHeight(34)
    b.setAutoDefault(False)
    if symbol:
        b.setIcon(icon(symbol, "white" if kind == "primary" else BLUE))
        b.setIconSize(QSize(17, 17))
    b.clicked.connect(lambda checked=False: fn())
    return b


def divider():
    f = QFrame()
    f.setFixedHeight(1)
    f.setStyleSheet("background:#e3e9f1;border:0;")
    return f


def scroll(content):
    q = QScrollArea()
    q.setWidgetResizable(True)
    q.setFrameShape(QFrame.NoFrame)
    q.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    q.setWidget(content)
    q.viewport().setAutoFillBackground(False)
    content.setAutoFillBackground(False)
    return q


class Choice(QComboBox):
    """Use the same item spacing, colors and keyboard behavior across selectors."""

    def __init__(self, parent=None):
        super().__init__(parent)
        view = QListView()
        view.setFrameShape(QFrame.NoFrame)
        view.setSpacing(1)
        view.setMouseTracking(True)
        self.setView(view)
        self.setMaxVisibleItems(9)


def style(app):
    app.setStyle("Fusion")
    from PySide6.QtGui import QFontDatabase

    family = "Microsoft YaHei UI" if os.name == "nt" else "PingFang SC"
    if os.name == "nt" and family not in QFontDatabase.families():
        font_id = QFontDatabase.addApplicationFont(str(HERE / "NotoSansSC.ttf"))
        names = QFontDatabase.applicationFontFamilies(font_id)
        if names:
            family = names[0]
    font = QFont(family)
    font.setPixelSize(14)
    app.setFont(font)
    app.setStyleSheet(
        """
 QWidget {color:#1B2C47; selection-background-color:#2263d8;selection-color:white;}
 QWidget#main,QDialog,QMessageBox{background:#FFFFFF;}
 QFrame#side{background:#f4f7fc;border:0;border-right:1px solid #e5ebf4}
 QFrame#panel,QFrame#tile{background:white;border:1px solid #dfe6f1;border-radius:13px;}
 QFrame#tile:hover{border:1px solid #7fa9fc;background:#f9fbff}
 QFrame#hero{border:1px solid #d5e5ff;border-radius:17px;background:qlineargradient(x1:0,y1:0,x2:1,y2:0.72,stop:0 #f2f7ff,stop:1 #deedff);}
 QFrame#banner{border:0;border-radius:10px;background:#f2f6fe}
 QFrame#warning{border:1px solid #f6deac;border-radius:9px;background:#fff7eb;}
 QScrollArea, QScrollArea>QWidget>QWidget{background:transparent;border:0}
 QScrollBar:vertical{background:transparent;width:8px;margin:0}
 QScrollBar::handle:vertical{background:#dae3f0;border-radius:4px;min-height:20px}
 QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0}
 QPushButton,QComboBox,QLineEdit,QSpinBox,QPlainTextEdit,QTextEdit,QListWidget{border:1px solid #d9e2ef;background:#fff;border-radius:8px;padding:7px 11px;font-size:14px}
 QPushButton:hover{background:#f4f8ff;border-color:#9ab5ee} QPushButton:pressed{background:#d4e4ff}
 QPushButton:focus, QLineEdit:focus,QPlainTextEdit:focus,QComboBox:focus,QTextEdit:focus{border-color:#377dfa}
 QPushButton:disabled{background:#edf2f8;color:#8798b0;border-color:#edf2f8}
 QPushButton#primary{color:#fff;background:#1d60df;font-weight:600;border:1px solid #1d60df;padding:8px 17px}
 QPushButton#primary:hover{background:#104bc6} QPushButton#primary:disabled{background:#a3bff0;border-color:#a3bff0}
 QPushButton#link{background:transparent;border:0;color:#185bd8;padding:3px 4px}
 QPushButton#link:hover{background:#eff5ff}
 QPushButton#nav{text-align:left;border:0;background:transparent;padding:10px 14px;border-radius:9px;color:#354964;font-size:15px}
 QPushButton#nav:checked{background:#e0ebff;color:#134fcb;font-weight:600} QPushButton#nav:hover:!checked{background:#e9eff9}
 QComboBox::drop-down{border:none;width:24px} QComboBox::down-arrow{width:14px;height:14px;image:url("__CHEVRON__");} QComboBox QAbstractItemView,QMenu{background:white;color:#1b2c47;selection-background-color:#dfebff;selection-color:#104bc6;padding:4px;border:1px solid #dce6ef}
 QComboBox {padding-right:25px}
 QComboBox QAbstractItemView::item{padding:6px 9px;border-radius:6px;min-height:21px}
 QComboBox QAbstractItemView::item:selected{background:#e2edff;color:#104bc6}
 QMenu::item{padding:7px 18px;border-radius:6px} QMenu::item:selected{background:#e4eeff;color:#134fcb}
 QCheckBox{spacing:8px} QCheckBox::indicator{width:16px;height:16px;border-radius:5px;border:1px solid #b9c8db;background:white}
 QCheckBox::indicator:checked{image:url("__CHECK__");background:#2066df;border:1px solid #2066df;}
 QToolTip{color:#162539;background:white;padding:5px;border:1px solid #d7e2ef}
 QListWidget::item{padding:7px} QListWidget::item:selected{color:#144fba;background:#e6efff;border-radius:5px}
 """.replace("__CHEVRON__", (HERE / "chevron.svg").as_posix()).replace(
            "__CHECK__", (HERE / "check.svg").as_posix()
        )
    )


class Tile(QFrame):
    activated = Signal()

    def __init__(self, key, title, subtitle, callback):
        super().__init__()
        self.setObjectName("tile")
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self.activated.connect(callback)
        self.setAccessibleName(title)
        self.setMinimumHeight(91)
        l = row(self, 11, (15, 12, 13, 12))
        fg, bg = COLORS[key]
        f = panel("tint")
        f.setStyleSheet(f"QFrame#tint{{background:{bg};border:0;border-radius:11px}}")
        f.setFixedSize(41, 41)
        p = row(f, 0, 0)
        p.addWidget(glyph(key, fg, 23), 0, Qt.AlignCenter)
        l.addWidget(f)
        t = col(space=6)
        t.addStretch()
        name = label(title, 15, True)
        name.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        short = label(subtitle, 12, False, "#687B95")
        short.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        t.addWidget(name)
        t.addWidget(short)
        t.addStretch()
        l.addLayout(t, 1)
        self.setToolTip(title + " · " + subtitle)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self.rect().contains(e.position().toPoint()):
            self.activated.emit()

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key_Return, Qt.Key_Space, Qt.Key_Enter):
            self.activated.emit()
        else:
            super().keyPressEvent(e)


class LanguageSwitch(QWidget):
    """Two persistent, keyboard-accessible options with a sliding glass thumb."""

    changed = Signal(int)

    def __init__(self, english):
        super().__init__()
        from PySide6.QtCore import QEasingCurve, QVariantAnimation

        self.setFixedHeight(40)
        self.setMinimumWidth(166)
        self.setAccessibleName("界面语言 / Language")
        self.selection = int(english)
        self.posx = float(self.selection)
        self.motion = QVariantAnimation(self)
        self.motion.setDuration(180)
        self.motion.setEasingCurve(QEasingCurve.OutCubic)
        self.motion.valueChanged.connect(self.advance)
        self.tabs = []
        holder = row(self, 0, 4)
        for j, name in enumerate(("简体中文", "English")):
            b = QPushButton(name)
            b.setFixedHeight(32)
            b.setCheckable(True)
            b.setAutoDefault(False)
            b.setAccessibleName(name)
            b.setCursor(Qt.PointingHandCursor)
            b.setStyleSheet("""
                QPushButton{background:transparent;border:1px solid transparent;
                font-size:13px;color:#485f7b;font-weight:500;border-radius:14px;padding:0 4px;}
                QPushButton:checked{color:#1555c8;font-weight:650;}
                QPushButton:hover:!checked {color:#134fae;background:rgba(255,255,255,72)}
                QPushButton:focus {border-color:#82b4f9;}
            """)
            b.setChecked(self.selection == j)
            b.clicked.connect(lambda checked=False, index=j: self.moveTo(index))
            self.tabs.append(b)
            holder.addWidget(b, 1)

    def advance(self, pos):
        self.posx = float(pos)
        self.update()

    def moveTo(self, index, notify=True):
        for i, btn in enumerate(self.tabs):
            btn.setChecked(i == index)
        if index == self.selection:
            return
        self.selection = index
        self.motion.stop()
        self.motion.setStartValue(self.posx)
        self.motion.setEndValue(float(index))
        self.motion.start()
        if notify:
            self.changed.emit(index)

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Left, Qt.Key_Right):
            idx = int(event.key() == Qt.Key_Right)
            self.moveTo(idx)
            self.tabs[idx].setFocus()
            return
        super().keyPressEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(self.rect()).adjusted(0.6, 0.6, -0.6, -0.6)
        p.setPen(QColor(143, 175, 214, 73))
        p.setBrush(QColor(156, 185, 224, 57))
        p.drawRoundedRect(rect, 19, 19)
        width = (self.width() - 8) / 2
        knob = QRectF(4 + width * self.posx, 4, width, 32)
        p.setPen(Qt.NoPen)
        for i in (2, 1):
            p.setBrush(QColor(67, 103, 158, 18))
            p.drawRoundedRect(knob.adjusted(-i / 2, -i / 2, i / 2, 1 + i / 2), 16, 16)
        p.setBrush(QColor(255, 255, 255, 247))
        p.setPen(QColor(255, 255, 255, 255))
        p.drawRoundedRect(knob, 16, 16)
        p.end()
