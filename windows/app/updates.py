"""Read public release metadata in the background. No installer is fetched or executed."""

import json
import queue
import re
import threading
import urllib.request
from dataclasses import dataclass
from urllib.parse import urlsplit

from design import BLUE, button, col, label, panel, rice, row, scroll, tip
from PySide6.QtCore import QObject, Qt, QTimer, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QApplication, QDialog, QLabel, QPushButton, QWidget

VERSION = "1.1.1"
PROJECT = "SupeR1cee/RiceClick"
REPO = "https://github.com/" + PROJECT
API = "https://api.github.com/repos/" + PROJECT + "/releases/latest"
FEED = REPO + "/releases/latest/download/RiceClick-update.json"
TAG = re.compile(r"v?([0-9]{1,7})\.([0-9]{1,7})\.([0-9]{1,7})")
LIMIT = 1_000_000


def number(tag):
    match = TAG.fullmatch(tag) if isinstance(tag, str) else None
    if not match:
        raise ValueError("Invalid version")
    return tuple(int(s) for s in match.groups())


def format_notes(body, en):
    zh, english, rest = [], [], []
    active = rest
    for line in body.replace("\r", "").splitlines():
        line = line.strip()
        if line.startswith("#"):
            title = line.strip("# ").lower().replace("’", "'")
            if title in ("这次更新", "更新内容", "本次更新", "版本更新", "更新说明"):
                active = zh
            elif title in ("what's new", "whats new", "changes", "release highlights"):
                active = english
            else:
                active = rest
            continue
        if not line or line.startswith(("<!--", "~~~", "```", "|", "![", "**[")):
            continue
        line = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", line)
        line = re.sub(r"https?://\S+|<[^>]*>", "", line)
        line = re.sub(r"^(?:[-*+•]|[0-9]+[.)、])\s*", "", line)
        line = re.sub(r"[\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069]", "", line)
        line = line.replace("`", "").replace("**", "").strip()
        if line and len(active) < 10:
            active.append(line[:240] + ("…" if len(line) > 240 else ""))
    options = (english, zh) if en else (zh, english)
    return (
        options[0]
        or options[1]
        or rest
        or ["See the release page for details." if en else "详细改动请查看本次发布说明。"]
    )


@dataclass(frozen=True)
class Release:
    tag: str
    body: str

    @property
    def version(self):
        return self.tag.removeprefix("v")

    @property
    def link(self):
        return REPO + "/releases/tag/" + self.tag


def read_release(payload, current=VERSION):
    if len(payload) > LIMIT:
        raise ValueError("Oversize release response")
    obj = json.loads(payload)
    if not isinstance(obj, dict) or obj.get("draft") is not False or obj.get("prerelease") is not False:
        raise ValueError("Not a stable release")
    tag = obj.get("tag_name")
    newer = number(tag) > number(current)
    release = Release(tag, obj.get("body") or "")
    if not isinstance(release.body, str) or obj.get("html_url") != release.link:
        raise ValueError("Not an official RiceClick release")
    if not newer:
        return None
    names = [s.get("name") for s in obj.get("assets", []) if isinstance(s, dict)]
    if not any(
        isinstance(n, str)
        and n.lower().startswith("riceclick-")
        and n.lower().endswith(("-windows-x64.zip", "-windows-x64.exe", "-windows-x64.msi"))
        for n in names
    ):
        raise ValueError("No Windows x64 download")
    return release


def allowed_redirect(url):
    try:
        target = urlsplit(url)
        if target.scheme != "https" or target.fragment:
            return False
        if target.netloc == "github.com":
            return (
                bool(
                    re.fullmatch(
                        "/" + PROJECT + r"/releases/download/v?[0-9]+\.[0-9]+\.[0-9]+/RiceClick-update\.json",
                        target.path,
                    )
                )
                and not target.query
            )
        return target.netloc in ("release-assets.githubusercontent.com", "objects.githubusercontent.com")
    except ValueError:
        return False


class ReleaseRedirect(urllib.request.HTTPRedirectHandler):
    max_redirections = 3

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if req.full_url == API or not allowed_redirect(newurl):
            return None
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch_latest():
    opener = urllib.request.build_opener(ReleaseRedirect())
    for url in (API, FEED):
        try:
            request = urllib.request.Request(
                url,
                headers={
                    "User-Agent": "RiceClick",
                    "Accept": "application/vnd.github+json" if url == API else "application/octet-stream",
                    "Cache-Control": "no-cache",
                },
            )
            with opener.open(request, timeout=6) as response:
                if response.status == 200:
                    return read_release(response.read(LIMIT + 1))
        except Exception:
            continue
    raise OSError("Update information unavailable")


class ReleaseDialog(QDialog):
    def __init__(self, win, release, current=VERSION):
        super().__init__(win)
        t = win.tr2
        self.setWindowTitle(t("发现新版本", "Update available"))
        self.setMinimumWidth(446)
        self.resize(492, 414)
        self.setStyleSheet(
            "QDialog{background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #e5f1ff,stop:0.52 #f6fbff,stop:1 #eff0ff);} QFrame#panel{background:rgba(255,255,255,190);border:1px solid white;border-radius:16px;}"
        )
        outer = col(self, 15, 22)
        header = row(space=14)
        header.addWidget(rice(61))
        texts = col(space=4)
        texts.addWidget(label(t("发现新版本", "Update available"), 13, True, BLUE))
        texts.addWidget(label("RiceClick  " + release.version, 24, True))
        texts.addWidget(tip(t("当前版本 ", "Installed version ") + current))
        header.addLayout(texts, 1)
        outer.addLayout(header)
        card = panel()
        stack = col(card, 10, 16)
        stack.addWidget(label(t("这次更新了什么", "What’s new"), 16, True))
        content = QWidget()
        details = col(content, 9)
        for line in format_notes(release.body, win.en):
            point = row(space=9)
            point.addWidget(label("•", 16, True, BLUE), 0, Qt.AlignTop)
            item = label(line, 14, False, "#284360", True)
            item.setTextInteractionFlags(Qt.TextSelectableByMouse)
            point.addWidget(item, 1)
            details.addLayout(point)
        details.addStretch()
        stack.addWidget(scroll(content), 1)
        outer.addWidget(card, 1)
        actions = row()
        actions.addStretch()
        later = button(t("稍后提醒", "Remind me later"), self.reject)
        actions.addWidget(later)
        actions.addWidget(button(t("查看下载", "View download"), self.accept, "primary"))
        outer.addLayout(actions)
        later.setFocus()


class UpdateCheck(QObject):
    def __init__(self, win):
        super().__init__(win)
        self.win = win
        self.results = queue.SimpleQueue()
        self.timer = QTimer(self)
        self.timer.setInterval(160)
        self.timer.timeout.connect(self.poll)
        self.running = False
        self.manual = False
        self.status = "idle"
        self.available = None
        self.pending = False
        self.dialog = None

    def request(self, manual=False, fetch=fetch_latest):
        if not manual and not self.win.state.get("checkOnOpen", True):
            return
        if self.dialog is not None:
            self.dialog.raise_()
            return
        self.manual = manual or self.manual
        if self.running:
            return
        self.status = "checking"
        self.running = True
        self.pending = False
        self.refresh()
        results = self.results

        def lookup():
            try:
                results.put(("ok", fetch()))
            except Exception:
                results.put(("failed", None))

        threading.Thread(target=lookup, name="RiceClick release check", daemon=True).start()
        self.timer.start()

    def refresh(self):
        win = self.win
        if win.index != 7 or not win.main:
            return
        text = win.main.findChild(QLabel, "versionStatus")
        check = win.main.findChild(QPushButton, "checkVersion")
        if not text or not check:
            return
        t = win.tr2
        text.setText(
            {
                "idle": t(
                    "有新版时会显示版本号和更新内容。", "See the version and changes when an update is ready."
                ),
                "checking": t("正在检查更新…", "Checking for updates…"),
                "failed": t("暂时无法检查更新，请稍后重试。", "Unable to check right now. Try again later."),
                "current": t("已是最新版本", "Up to date"),
                "available": t("发现新版本 ", "New version ")
                + (self.available.version if self.available else ""),
            }[self.status]
        )
        check.setEnabled(not self.running)

    def poll(self):
        if self.running:
            try:
                outcome, self.available = self.results.get_nowait()
            except queue.Empty:
                return
            self.running = False
            self.status = "failed" if outcome == "failed" else "available" if self.available else "current"
            self.refresh()
            self.pending = bool(self.available)
        if (
            not self.pending
            or not self.win.isVisible()
            or (not self.manual and not self.win.state.get("checkOnOpen", True))
        ):
            self.pending = False
            self.manual = False
            self.timer.stop()
            return
        if self.win.running or QApplication.activeModalWidget() or QApplication.activePopupWidget():
            return
        self.timer.stop()
        self.manual = False
        self.pending = False
        release = self.available
        dlg = ReleaseDialog(self.win, release)
        self.dialog = dlg

        def closed(code):
            self.dialog = None
            dlg.deleteLater()
            if code == QDialog.Accepted:
                QDesktopServices.openUrl(QUrl(release.link))

        dlg.finished.connect(closed)
        dlg.open()
