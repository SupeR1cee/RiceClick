"""Luminous, cached material behind content. No screen capture or desktop reads."""

from __future__ import annotations

import ctypes
import os
import sys

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QImage,
    QLinearGradient,
    QPainter,
    QRadialGradient,
)
from PySide6.QtWidgets import QWidget


def accessibility_mode():
    if sys.platform != "win32":
        return False
    try:
        import winreg

        class Contrast(ctypes.Structure):
            _fields_ = [("size", ctypes.c_uint), ("flags", ctypes.c_uint), ("scheme", ctypes.c_wchar_p)]

        hc = Contrast()
        hc.size = ctypes.sizeof(hc)
        if ctypes.windll.user32.SystemParametersInfoW(0x0042, hc.size, ctypes.byref(hc), 0) and hc.flags & 1:
            return True
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
        ) as key:
            return winreg.QueryValueEx(key, "EnableTransparency")[0] == 0
    except OSError:
        return False


def set_system_backdrop(window, enabled):
    # Windows 11 22H2+. DWM owns frame and system material, never modify a user setting.
    if os.name != "nt" or sys.getwindowsversion().build < 22621:
        return False
    try:
        from ctypes import wintypes

        api = ctypes.windll.dwmapi.DwmSetWindowAttribute
        api.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
        api.restype = ctypes.c_long
        mode = ctypes.c_int(2 if enabled else 1)  # DWMSBT_MAINWINDOW / DWMSBT_NONE
        return api(int(window.winId()), 38, ctypes.byref(mode), ctypes.sizeof(mode)) == 0 and enabled
    except (AttributeError, OSError, ValueError):
        return False


def tint(hexcode, alpha):
    c = QColor(hexcode)
    c.setAlpha(alpha)
    return c


def backdrop():
    # A small off-screen texture is blurred once. Resize stays GPU/compositor-friendly.
    from PySide6.QtGui import QPixmap
    from PySide6.QtWidgets import (
        QGraphicsBlurEffect,
        QGraphicsScene,
    )

    size = QRectF(0, 0, 530, 375)
    source = QImage(530, 375, QImage.Format_ARGB32_Premultiplied)
    source.fill(QColor("#edf6ff"))
    p = QPainter(source)
    p.setRenderHint(QPainter.Antialiasing)
    for x, y, r, c, a in [
        (50, 65, 186, "#96caff", 224),
        (250, 5, 172, "#f5fcff", 255),
        (459, 2, 174, "#8dbeff", 231),
        (503, 110, 177, "#b5f1fa", 222),
        (296, 210, 160, "#c5d2ff", 183),
        (452, 347, 196, "#e2d8ff", 202),
        (63, 346, 194, "#b8ecff", 190),
        (236, 347, 147, "#ffffff", 220),
    ]:
        g = QRadialGradient(x, y, r)
        g.setColorAt(0, tint(c, a))
        g.setColorAt(1, tint(c, 0))
        p.fillRect(size, g)
    # Faint overlaid arcs behind the frosted panel, intentionally confined to the edges.
    p.setPen(Qt.NoPen)
    for x, y, r, c, a in [
        (456, -60, 169, "#6daeff", 95),
        (507, 22, 160, "#abdeff", 160),
        (540, 52, 149, "#cffaff", 189),
        (-8, 274, 119, "#9bdafe", 86),
        (40, 364, 146, "#dceaff", 130),
    ]:
        g = QLinearGradient(x - r, y + r, x + r, y - r)
        g.setColorAt(0, tint(c, 12))
        g.setColorAt(0.48, tint(c, a))
        g.setColorAt(1, tint("#f6fffe", 189))
        p.setBrush(g)
        p.drawEllipse(QPointF(x, y), r, r)
    p.end()
    scene = QGraphicsScene()
    item = scene.addPixmap(QPixmap.fromImage(source))
    blur = QGraphicsBlurEffect()
    blur.setBlurRadius(21)
    item.setGraphicsEffect(blur)
    result = QImage(source.size(), source.format())
    result.fill(QColor("#eff6ff"))
    p = QPainter(result)
    scene.render(p, size, size)
    p.end()
    return result


GLASS = """
QWidget#main[glass="true"] QWidget#surface {background:transparent;}
QWidget#main[glass="true"] QFrame#side{background:rgba(255,255,255,138);border-right:1px solid rgba(255,255,255,210);}
QWidget#main[glass="true"] QFrame#panel,QWidget#main[glass="true"] QFrame#tile {
 background:qlineargradient(x1:0,y1:0,x2:.8,y2:1,stop:0 rgba(255,255,255,213),stop:1 rgba(255,255,255,144));
 border:1px solid rgba(255,255,255,233);border-radius:16px;
}
QWidget#main[glass="true"] QFrame#tile:hover{background:rgba(255,255,255,236);border:1px solid #92bdff;}
QWidget#main[glass="true"] QFrame#hero {
 background:qlineargradient(x1:0,y1:0,x2:1,y2:.4,stop:0 rgba(255,255,255,203),stop:.5 rgba(241,249,255,151),stop:1 rgba(252,254,255,87));
 border:1px solid rgba(255,255,255,230);border-radius:21px;
}
QWidget#main[glass="true"] QPushButton#nav:checked {background:rgba(255,255,255,200);border:1px solid rgba(255,255,255,240);border-radius:12px;padding-left:13px;color:#1357cf;}
QWidget#main[glass="true"] QPushButton#nav:hover:!checked {background:rgba(255,255,255,130);}
QWidget#main[glass="true"] QComboBox {background:rgba(255,255,255,159);border:1px solid rgba(255,255,255,220);}
QWidget#main[glass="true"] QPushButton#primary {background:qlineargradient(x1:0,y1:0,x2:.2,y2:1,stop:0 #3786fc,stop:1 #175bdf);border:1px solid #3678ee;border-radius:11px;}
QWidget#main[glass="true"] QPushButton#primary:hover{background:#134fc4;}
QWidget#main[glass="true"] QPushButton#primary:disabled{background:#a0bbda;border-color:#a0bbda;}
QWidget#main[glass="true"] QFrame#hero QPushButton[objectName=""] {background:rgba(255,255,255,200);border:1px solid #d7e7f7;border-radius:11px;}
"""


class MaterialWindow(QWidget):
    def init_material(self):
        self.artwork = None
        self.glass_allowed = not accessibility_mode()
        self.setGlass(self.state.get("glass", True), save=False)

    def setGlass(self, on, save=True):
        if save:
            self.state["glass"] = bool(on)
            self.save()
        on = bool(on and self.glass_allowed)
        if on and self.artwork is None:
            self.artwork = backdrop()
        self.setProperty("glass", on)
        self.setStyleSheet(GLASS if on else "")
        if self.isVisible():
            self.system_material = set_system_backdrop(self, on)
        self.update()

    def showEvent(self, event):
        super().showEvent(event)
        self.system_material = set_system_backdrop(self, bool(self.property("glass")))

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        if self.property("glass"):
            p.drawImage(self.rect(), self.artwork)
        else:
            p.fillRect(self.rect(), QColor("white"))
        p.end()
