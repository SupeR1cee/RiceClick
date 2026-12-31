import copy
import json
from pathlib import Path

from assistant_api import PROFILES, PROTOCOLS, endpoint, parse_recipe, recipe
from design import (
    BLUE,
    DEV,
    HERE,
    RES,
    TOOLS,
    Choice,
    button,
    col,
    divider,
    label,
    panel,
    rice,
    row,
    tip,
)
from platform_integration import WINDOWS, KeyStore, registered, shell_enable
from PySide6.QtCore import QTimer, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QCheckBox, QFileDialog, QLineEdit, QMessageBox
from studio import Window
from tasks import (
    chat,
    confirm,
    edit_recipe,
    get_files,
    handle,
    path_open,
    run_job,
    safe,
    save_recipe,
    summary,
)
from updates import REPO, VERSION, UpdateCheck


class Client(Window):
    def __init__(self, state):
        self.vault = KeyStore(state.base)
        self.running = False
        super().__init__(state)

        self.updater = UpdateCheck(self)
        self.check_on_show = False

    def showEvent(self, event):
        super().showEvent(event)
        if self.check_on_show:
            self.check_on_show = False
            QTimer.singleShot(280, self.updater.request)

    def go(self, i):
        super().go(i)
        if i == 7 and hasattr(self, "updater"):
            self.updater.refresh()

    def handle(self, files, op=None):
        if self.running:
            return
        self.running = True
        try:
            return safe(self, lambda: handle(self, list(dict.fromkeys(str(p) for p in files)), op))
        finally:
            self.running = False

    def recipes(self):
        choices = []
        for rec in self.state.get("recipes", []):
            try:
                choices.append(parse_recipe(rec, True))
            except (ValueError, TypeError):
                continue
        folder = RES.parent / "examples" if DEV else HERE / "examples"
        for p in sorted(folder.glob("*.en.riceclick" if self.en else "*.zh.riceclick")):
            r = parse_recipe(json.loads(p.read_text("utf-8")), True)
            if not any(c["name"] == r["name"] for c in choices):
                choices.append(r)
        return choices

    def set(self, key, value):
        self.state[key] = value
        self.save()

    def toggle(self, name, default, text, fn=None):
        item = QCheckBox(text)
        item.setChecked(self.state.get(name, default))
        item.toggled.connect(fn or (lambda on: self.set(name, on)))
        return item

    def settings_page(self, i, l):
        {
            2: self.recipe_page,
            3: self.history,
            4: self.menu_config,
            5: self.models,
            6: self.general,
            7: self.about,
        }[i](l)

    def general(self, l):
        t = self.tr2
        f = panel()
        u = col(f, 13, 18)
        l.addWidget(f)
        u.addWidget(label(t("外观与偏好", "Appearance & preferences"), 16, True))
        glass = self.toggle("glass", True, t("毛玻璃效果", "Frosted glass"), lambda on: self.setGlass(on))
        glass.setEnabled(self.glass_allowed)
        u.addWidget(glass)
        u.addWidget(
            tip(
                t(
                    "半透明侧栏、柔和背景和玻璃卡片。尊重系统的减少透明度设置。",
                    "Translucent surfaces respect system accessibility settings.",
                )
            )
        )
        u.addWidget(divider())
        u.addWidget(
            self.toggle("sample", True, t("图片预览时显示前后对比", "Show before and after comparisons"))
        )
        u.addWidget(
            self.toggle("suggest", True, t("根据选择的文件推荐操作", "Suggest actions for the selection"))
        )
        f = panel()
        u = col(f, 12, 18)
        l.addWidget(f)
        u.addWidget(label(t("保存结果", "Save results"), 16, True))
        combo = Choice()
        for key, z, e in [
            ("near", "原文件旁", "Next to originals"),
            ("fixed", "固定目录", "Fixed folder"),
            ("ask", "每次询问", "Ask every time"),
        ]:
            combo.addItem(t(z, e), key)
        combo.setCurrentIndex(max(0, combo.findData(self.state.get("output", "near"))))
        u.addWidget(combo)
        ln = row()
        where = tip(self.state.get("folder", "") or t("尚未选择", "Not selected"))
        ln.addWidget(where, 1)

        def change():
            name = QFileDialog.getExistingDirectory(self, t("选择保存位置", "Choose destination"))
            if name:
                self.set("folder", name)
                where.setText(name)
                combo.setCurrentIndex(1)

        ln.addWidget(button(t("更改…", "Change…"), change))
        u.addLayout(ln)
        combo.currentIndexChanged.connect(lambda _: self.set("output", combo.currentData()))
        tag = QLineEdit(self.state.get("folderName", ""))
        tag.setMaxLength(60)
        tag.setPlaceholderText(t("结果文件夹标签（可选）", "Output folder label (optional)"))
        tag.editingFinished.connect(lambda: self.set("folderName", tag.text().strip()))
        u.addWidget(tag)
        u.addWidget(
            tip(
                t(
                    "每次新建 RiceClick-日期时间 文件夹，不覆盖原件。",
                    "A new timestamped folder is created for every run.",
                )
            )
        )
        l.addStretch()

    def recipe_page(self, l):
        t = self.tr2
        h = row()
        l.addLayout(h)

        def create(initial):
            candidate = edit_recipe(self, copy.deepcopy(initial), creating=True)
            save_recipe(self, candidate)

        def load():
            p = QFileDialog.getOpenFileName(
                self, t("导入动作", "Import recipe"), "", "RiceClick (*.riceclick *.ricebox)"
            )[0]
            if p:
                self.import_recipe(Path(p))

        h.addWidget(
            button(
                t("新建动作", "New recipe"), lambda: safe(self, lambda: create(recipe([]))), "primary", "plus"
            )
        )
        h.addWidget(button(t("导入…", "Import…"), lambda: safe(self, load)))
        h.addStretch()
        l.addWidget(
            tip(
                t(
                    "单次最多 12 步。点编辑调整参数，或直接运行预设。",
                    "Adjust up to 12 steps or run a built-in recipe.",
                )
            )
        )
        custom = self.state.get("recipes", [])

        def export(r):
            if not confirm(
                self,
                t("确认导出以下步骤和参数？", "Export these steps and parameters?"),
                summary(self, r) + "\n" + " · ".join(a["arg"] for a in r["steps"]),
            ):
                return
            p = QFileDialog.getSaveFileName(
                self, t("导出动作", "Export recipe"), "Recipe.riceclick", "RiceClick (*.riceclick)"
            )[0]
            if p:
                Path(p).write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")

        def remove(rec):
            if confirm(self, t("移除常用动作？", "Remove recipe?"), rec["name"]):
                self.set("recipes", [r for r in custom if r["name"] != rec["name"]])
                self.go(2)

        for r in self.recipes():
            f = panel()
            v = col(f, 9, 15)
            l.addWidget(f)
            line = row()
            v.addLayout(line)
            line.addWidget(label(r["name"], 15, True, wrap=True), 1)
            line.addWidget(
                button(
                    t("运行", "Run"),
                    lambda r=r: safe(self, lambda: self.handle(get_files(self), r)),
                    "primary",
                )
            )
            line.addWidget(button(t("编辑", "Edit"), lambda r=r: safe(self, lambda: create(r))))
            line.addWidget(button(t("导出", "Export"), lambda r=r: safe(self, lambda: export(r))))
            if r in custom:
                line.addWidget(button(t("移除", "Remove"), lambda r=r: remove(r), "link"))
            v.addWidget(tip(summary(self, r)))
        l.addStretch()

    def import_recipe(self, path):
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 65535:
            raise ValueError("Invalid action file")
        r = parse_recipe(json.loads(path.read_text("utf-8-sig")), True)
        run_job(self, dict(mode="validate", steps=r["steps"], sequence=r["sequence"]))
        details = "\n".join(
            str(i + 1) + ". " + TOOLS[s["op"]]["en" if self.en else "zh"] + " · " + s["arg"]
            for i, s in enumerate(r["steps"])
        )
        if confirm(self, self.tr2("导入动作？", "Import recipe?") + " " + r["name"], details):
            save_recipe(self, r)
            self.go(2)

    def history(self, l):
        t = self.tr2
        h = row()
        l.addLayout(h)

        def wipe():
            if self.state.get("history") and not confirm(
                self,
                t("清空记录？", "Clear history?"),
                t("保留已经生成的结果。", "Generated files are kept."),
            ):
                return False
            self.set("history", [])
            return True

        def memory(on):
            if on or wipe():
                self.set("remember", on)
            self.go(3)

        h.addWidget(
            self.toggle("remember", True, t("记住最近 40 次本机操作", "Keep the last 40 local runs"), memory)
        )
        h.addStretch()
        h.addWidget(button(t("清空", "Clear"), lambda: wipe() and self.go(3)))
        l.addWidget(
            tip(
                t(
                    "历史包含参数和输出位置，不保存密钥或对话。撤销会先检查文件是否被改动。",
                    "History stores output locations and parameters. Undo checks for changes first.",
                )
            )
        )
        if not self.state.get("history"):
            l.addWidget(label(t("暂无处理记录。", "No history yet."), 16, True))

        def undo(item):
            if not confirm(
                self,
                t("将此次未修改的输出移到回收站？", "Move unchanged output to Recycle Bin?"),
                item["output"],
            ):
                return
            run_job(self, dict(mode="verify", out=item["output"], resultSignature=item["signature"]))
            from send2trash import send2trash

            send2trash(item["output"])
            self.set("history", [i for i in self.state["history"] if i != item])
            self.go(3)

        for item in self.state.get("history", []):
            f = panel()
            v = col(f, 10, 16)
            l.addWidget(f)
            r = item["recipe"]
            v.addWidget(label(summary(self, r), 15, True, wrap=True))
            v.addWidget(tip(item["when"] + "   ·   " + item["output"]))
            h = row()
            v.addLayout(h)
            h.addWidget(
                button(t("打开", "Open"), lambda item=item: safe(self, lambda: path_open(item["output"])))
            )
            h.addWidget(
                button(
                    t("再次使用", "Reuse"), lambda r=r: safe(self, lambda: self.handle(get_files(self), r))
                )
            )
            h.addWidget(
                button(t("存为动作", "Save recipe"), lambda r=r: safe(self, lambda: save_recipe(self, r)))
            )
            h.addStretch()
            h.addWidget(button(t("撤销…", "Undo…"), lambda item=item: safe(self, lambda: undo(item)), "link"))
        l.addStretch()

    def preview_menu(self, kind):
        # Use only sample metadata to populate the menu. An action always needs a real selection.
        import tempfile

        from quick import QuickMenu

        with tempfile.TemporaryDirectory(prefix="RiceClick-") as d:
            samples = {"image": RES / "assets/Mascot.png", "video": Path(d) / "sample.mp4", "folder": Path(d)}
            popup = QuickMenu([str(samples[kind])], self.state, self, preview=True)
            if not popup.exec():
                return
            key = popup.result_key
        if key == "settings":
            self.go(6)
        elif key:
            self.pick(key, folder=kind == "folder")

    def menu_config(self, l):
        t = self.tr2
        f = panel()
        u = col(f, 11, 16)
        l.addWidget(f)
        enabled = registered()

        def register():
            shell_enable(not enabled, self.en)
            self.go(4)

        h = row()
        u.addLayout(h)
        h.addWidget(label(t("文件资源管理器", "File Explorer"), 16, True), 1)
        b = button(
            t("移除右键入口", "Remove menu") if enabled else t("启用右键入口", "Enable menu"),
            lambda: safe(self, register),
            "primary",
        )
        h.addWidget(b)
        b.setEnabled(WINDOWS and not DEV)
        u.addWidget(
            tip(
                t(
                    "从固定目录启用，不需要管理员权限。Windows 11 可能需要点「显示更多选项」。单个文件可直接右键，多选用「发送到 → RiceClick」。移动或删除应用前请先移除入口。",
                    "Enable from a permanent folder. Use Show more options on Windows 11. For multiple files use Send to → RiceClick. Remove the menu before moving the app.",
                )
            )
        )
        if not WINDOWS:
            u.addWidget(
                label(
                    "Mac 预览不会更改访达。" if not self.en else "Preview mode leaves Finder unchanged.",
                    13,
                    True,
                    BLUE,
                )
            )
        previews = row(space=11)
        previews.addWidget(tip(t("预览右键菜单", "Preview menu")))
        for kind, zh, en in (
            ("image", "图片", "Image"),
            ("video", "视频", "Video"),
            ("folder", "文件夹", "Folder"),
        ):
            previews.addWidget(
                button(t(zh, en), lambda k=kind: safe(self, lambda: self.preview_menu(k)), "link")
            )
        previews.addStretch()
        u.addLayout(previews)
        l.addWidget(
            tip(
                t(
                    "勾选要在快捷区推荐的工具，星号表示优先显示，最多 5 个。",
                    "Select eligible quick actions. Pin up to five with the star.",
                )
            )
        )
        search = QLineEdit()
        search.setPlaceholderText(t("搜索动作", "Search"))
        l.addWidget(search)
        rows = []

        def toggle(k, key, on):
            result = list(self.state.get(key, []))
            if on and k not in result:
                result.append(k)
            if not on and k in result:
                result.remove(k)
            self.set(key, result)

        def star(k):
            now = k in self.state.get("pinned", [])
            if not now and len(self.state.get("pinned", [])) >= 5:
                QMessageBox.information(self, "RiceClick", t("最多置顶 5 个。", "Pin up to five."))
                return
            toggle(k, "pinned", not now)
            if not now:
                toggle(k, "hidden", False)
            self.go(4)

        for k, a in TOOLS.items():
            card = panel("panel")
            h = row(card, 8, (13, 4, 10, 4))
            l.addWidget(card)
            cb = QCheckBox(t(a["zh"], a["en"]))
            cb.setChecked(k not in self.state.get("hidden", []))
            cb.toggled.connect(lambda on, k=k: toggle(k, "hidden", not on))
            h.addWidget(cb, 1)
            h.addWidget(
                button("★" if k in self.state.get("pinned", []) else "☆", lambda k=k: star(k), "link")
            )
            rows.append((card, (a["zh"] + a["en"] + k).lower()))
        search.textChanged.connect(lambda txt: [c.setVisible(txt.casefold() in key) for c, key in rows])
        l.addStretch()

    def models(self, l):
        t = self.tr2
        f = panel()
        v = col(f, 12, 19)
        l.addWidget(f)
        provider = Choice()
        names = [
            "DeepSeek",
            "Qwen",
            "Kimi",
            "Zhipu GLM",
            "Doubao",
            "SiliconFlow",
            "MiniMax",
            "Baidu Qianfan",
            "Tencent Hunyuan",
            "OpenAI",
            "Claude",
            "Gemini",
            "OpenRouter",
            "Groq",
            "Mistral",
            "Azure OpenAI",
            "Ollama",
            "LM Studio",
            "Custom 1",
            "Custom 2",
            "Custom 3",
        ]
        provider.addItems(names if self.en else [p["name"] for p in PROFILES])
        wire = Choice()
        for k, desc in PROTOCOLS.items():
            wire.addItem(desc, k)
        base = QLineEdit()
        model = QLineEdit()
        key = QLineEdit()
        key.setEchoMode(QLineEdit.Password)
        key.setPlaceholderText(t("留空沿用该地址的密钥", "Leave blank to reuse saved key"))
        for caption, input in [
            (t("选择服务", "Provider"), provider),
            (t("接口协议", "Protocol"), wire),
            (t("服务地址", "Server URL"), base),
            (t("模型或接入点 ID", "Model ID"), model),
            ("API Key", key),
        ]:
            h = row()
            lbl = label(caption)
            lbl.setFixedWidth(142)
            h.addWidget(lbl)
            h.addWidget(input, 1)
            v.addLayout(h)
        v.addWidget(
            tip(
                t(
                    "请按自己账户填写模型 ID。百炼需替换工作空间与地域。远程服务要求 HTTPS；本机地址可不填密钥。",
                    "Enter your actual model ID and base URL. Use HTTPS except on loopback. Local models can run without a key.",
                )
            )
        )
        v.addWidget(
            tip(
                t("密钥受 Windows 当前用户保护。", "Keys are protected by Windows for this user.")
                if WINDOWS
                else t("Mac 预览只在内存保留临时密钥。", "Mac preview stores keys in memory only.")
            )
        )
        state = tip("")
        l.addWidget(state)

        def load(idx, defaults=False):
            p = PROFILES[idx] if defaults else self.state.get("profiles", {}).get(str(idx), PROFILES[idx])
            base.setText(p["base"])
            wire.setCurrentIndex(wire.findData(p["wire"]))
            model.setText(p["model"])
            key.clear()
            state.clear()

        def current():
            return dict(
                name=PROFILES[provider.currentIndex()]["name"],
                wire=wire.currentData(),
                base=base.text().strip(),
                model=model.text().strip(),
            )

        def act(kind):
            idx = provider.currentIndex()
            p = current()
            if kind == "remove":
                if confirm(self, t("移除当前地址的密钥？", "Forget key for this address?"), p["base"]):
                    self.vault.put(p, "")
                    key.clear()
                    state.setText(t("已移除", "Removed"))
                return
            url, _ = endpoint(p)
            if kind == "test":
                chat(self, "Reply OK.", "Hello", p, key.text().strip())
                state.setText(t("连接正常", "Connection OK"))
                return
            token = key.text().strip()
            if token:
                if any(c.isspace() for c in token):
                    raise ValueError("Invalid key")
                self.vault.put(p, token)
            self.state.setdefault("profiles", {})[str(idx)] = p
            self.set("model", idx)
            key.clear()
            state.setText(t("已保存　", "Saved  ") + url)

        provider.setCurrentIndex(self.state.get("model", 0))
        provider.currentIndexChanged.connect(load)
        load(provider.currentIndex())
        base.textEdited.connect(key.clear)
        wire.currentIndexChanged.connect(key.clear)
        h = row()
        l.addLayout(h)
        h.addWidget(button(t("恢复预设", "Defaults"), lambda: load(provider.currentIndex(), True)))
        for kind, n in [
            ("remove", t("移除密钥", "Forget key")),
            ("test", t("测试连接", "Test")),
            ("save", t("保存并使用", "Save & use")),
        ]:
            if kind == "test":
                h.addStretch()
            h.addWidget(
                button(n, lambda k=kind: safe(self, lambda: act(k)), "primary" if kind == "save" else "")
            )
        l.addWidget(
            tip(
                t(
                    "调用模型前会展示目标地址与内容。测试连接只发一条问候，服务商可能计费。",
                    "Every request shows the destination and text first. Testing sends a short greeting and may incur fees.",
                )
            )
        )
        l.addStretch()

    def about(self, l):
        t = self.tr2
        box = panel()
        q = col(box, 12, 19)
        l.addWidget(box)
        hero = row(space=13)
        hero.addWidget(rice(68))
        title = col(space=6)
        title.addWidget(label("RiceClick  " + VERSION, 22, True))
        title.addWidget(tip(t("米粒右键 · SupeR1cee · MIT 开源", "File tools · SupeR1cee · MIT")))
        hero.addLayout(title, 1)
        q.addLayout(hero)
        q.addWidget(divider())

        def toggle_auto(active):
            self.set("checkOnOpen", active)
            if active:
                self.updater.request()

        q.addWidget(
            self.toggle(
                "checkOnOpen", True, t("打开应用时自动检查更新", "Check for updates on launch"), toggle_auto
            )
        )
        q.addWidget(
            tip(
                t(
                    "仅向 GitHub 查询正式版本和更新说明，不会自动安装。",
                    "Uses GitHub to check stable releases and notes. Installation is manual.",
                )
            )
        )
        bar = row()
        check = button(t("检查更新", "Check now"), lambda: self.updater.request(manual=True), "checkVersion")
        bar.addWidget(check)
        status = tip("")
        status.setObjectName("versionStatus")
        bar.addWidget(status, 1)
        q.addLayout(bar)
        q.addWidget(divider())
        q.addWidget(label(t("隐私与数据", "Privacy"), 16, True))
        q.addWidget(
            tip(
                t(
                    "文件操作默认在电脑本地运行。模型问答经你确认后发送文本。历史记录保存在当前用户目录，可在「处理历史」中清空或关闭。",
                    "Offline actions stay on the computer. AI text requests require confirmation. Clear or disable local history on the History page.",
                )
            )
        )
        q.addWidget(
            tip(
                t(
                    "卸载时先在右键菜单页移除入口。按需删除模型密钥，退出后删除程序文件夹。结果和设置保留。",
                    "Remove the Explorer menu and saved keys as needed. Exit and delete the portable folder. Outputs and preferences are retained.",
                )
            )
        )
        q.addWidget(tip(t("设置位置　", "Settings location  ") + r"%LOCALAPPDATA%\RiceClick"))
        h = row()
        q.addLayout(h)
        for text, target in [
            ("GitHub", REPO),
            (t("查看最新版本", "Releases"), REPO + "/releases/latest"),
            (t("使用说明", "Help"), REPO + "/tree/main/windows"),
        ]:
            h.addWidget(button(text, lambda url=target: QDesktopServices.openUrl(QUrl(url)), "link"))
        h.addStretch()
        l.addStretch()
