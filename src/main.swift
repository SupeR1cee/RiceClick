import AppKit
import SwiftUI
import UniformTypeIdentifiers

final class Entry: NSMenuItem {
    let handler: () throws -> Void
    init(_ label: String, _ icon: String, _ fn: @escaping () throws -> Void) {
        handler = fn
        super.init(title: label, action: #selector(App.pick(_:)), keyEquivalent: "")
        image = NSImage(systemSymbolName: icon, accessibilityDescription: nil)
    }
    required init(coder: NSCoder) { fatalError() }
}
final class App: NSObject, NSApplicationDelegate, NSWindowDelegate {
    static let shared = App()
    let store = Store.shared
    var serial = 0
    var preferences: NSWindow?
    var pending: (() throws -> Void)?
    func applicationDidFinishLaunching(_ n: Notification) {
        buildMenuBar()
        NSApp.servicesProvider = self
    }
    func buildMenuBar() {
        let bar = NSMenu()
        func item(_ title: String, _ target: Selector, _ key: String, _ menu: NSMenu, delegate: Bool = false)
        {
            let b = menu.addItem(withTitle: title, action: target, keyEquivalent: key)
            if delegate { b.target = self }
        }
        func next(_ title: String) -> NSMenu {
            let entry = NSMenuItem()
            bar.addItem(entry)
            let m = NSMenu(title: title)
            entry.submenu = m
            return m
        }
        let primary = next("RiceClick")
        item(l("设置…", "Settings…"), #selector(openSettings), ",", primary, delegate: true)
        primary.addItem(.separator())
        item(l("隐藏 RiceClick", "Hide RiceClick"), #selector(NSApplication.hide(_:)), "h", primary)
        item(l("退出 RiceClick", "Quit RiceClick"), #selector(NSApplication.terminate(_:)), "q", primary)
        let file = next(l("文件", "File"))
        item(l("选择文件…", "Choose files…"), #selector(choose), "o", file, delegate: true)
        item(l("关闭", "Close"), #selector(NSWindow.performClose(_:)), "w", file)
        let edit = next(l("编辑", "Edit"))
        for (t, a, k) in [
            (l("撤销", "Undo"), "undo:", "z"), (l("剪切", "Cut"), "cut:", "x"), (l("复制", "Copy"), "copy:", "c"),
            (l("粘贴", "Paste"), "paste:", "v"), (l("全选", "Select All"), "selectAll:", "a"),
        ] { edit.addItem(withTitle: t, action: NSSelectorFromString(a), keyEquivalent: k) }
        NSApp.mainMenu = bar
    }
    @objc func openSettings() { settings(.general) }
    func settings(_ page: Page, reopened: Bool = false) {
        let shouldCheck = reopened || preferences?.isVisible != true
        store.page = page
        if preferences == nil {
            let w = NSWindow(
                contentRect: NSRect(x: 0, y: 0, width: 898, height: 655),
                styleMask: [.titled, .closable, .miniaturizable, .resizable], backing: .buffered, defer: false
            )
            w.title = "RiceClick"
            w.isOpaque = false
            w.backgroundColor = .clear
            w.titlebarAppearsTransparent = true
            w.contentMinSize = NSSize(width: 730, height: 485)
            w.setFrameAutosaveName("RiceClick Preferences")
            w.delegate = self
            w.isReleasedWhenClosed = false
            let host = NSHostingView(rootView: SettingsView(store: store))
            host.sizingOptions = []
            w.contentView = host
            if !w.setFrameUsingName("RiceClick Preferences") { w.center() }
            preferences = w
        }
        NSApp.setActivationPolicy(.regular)
        activate()
        preferences?.makeKeyAndOrderFront(nil)
        if shouldCheck {
            store.pendingRelease = nil
            Updates.check(store, automatic: true)
        }
    }
    func windowDidEndSheet(_ notification: Notification) {
        DispatchQueue.main.async { Updates.presentIfReady(self.store) }
    }
    func windowWillClose(_ n: Notification) {
        if n.object as? NSWindow === preferences {
            store.updateNotice = nil
            store.pendingRelease = nil
            preferences = nil
            NSApp.setActivationPolicy(.accessory)
        }
    }
    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { false }
    func applicationShouldTerminate(_ sender: NSApplication) -> NSApplication.TerminateReply {
        if store.busy {
            NSSound.beep()
            return .terminateCancel
        }
        return .terminateNow
    }
    func showOnLaunch() {
        let n = serial
        Timer.scheduledTimer(withTimeInterval: 0.45, repeats: false) { _ in
            if self.serial == n && !self.store.busy { self.settings(self.store.page, reopened: true) }
        }
    }
    func applicationOpenUntitledFile(_ sender: NSApplication) -> Bool {
        if serial == 0 { showOnLaunch() }
        return true
    }
    func applicationShouldHandleReopen(_ sender: NSApplication, hasVisibleWindows flag: Bool) -> Bool {
        showOnLaunch()
        return true
    }
    func application(_ sender: NSApplication, openFiles filenames: [String]) {
        sender.reply(toOpenOrPrint: .success)
        if filenames.count == 1 && ["riceclick", "ricebox"].contains(extname(filenames[0])) {
            serial += 1
            deferred {
                try Recipe.importURL(URL(fileURLWithPath: filenames[0]))
                self.settings(.recipes)
            }
        } else {
            schedule(filenames, "")
        }
    }
    func schedule(_ paths: [String], _ txt: String) {
        serial += 1
        RunLoop.main.perform { self.begin(paths, txt) }
    }
    func readFiles(_ pb: NSPasteboard) -> [String] {
        var files =
            (pb.readObjects(forClasses: [NSURL.self], options: [.urlReadingFileURLsOnly: true]) as? [URL]
            ?? [])
            .map { $0.path }
        if let names = pb.propertyList(forType: NSPasteboard.PasteboardType("NSFilenamesPboardType"))
            as? [String], names.count > files.count
        {
            files = names
        }
        return files
    }
    @objc func filesIn(
        _ pb: NSPasteboard, userData: String?, error: AutoreleasingUnsafeMutablePointer<NSString?>
    ) { schedule(readFiles(pb), "") }
    @objc func textIn(
        _ pb: NSPasteboard, userData: String?, error: AutoreleasingUnsafeMutablePointer<NSString?>
    ) { schedule([], String((pb.string(forType: .string) ?? "").prefix(20000))) }
    func begin(_ paths: [String], _ text: String) {
        if paths.isEmpty && text.isEmpty {
            settings(.home)
            return
        }
        activeTask {
            self.serial += 1
            activate()
            let m = self.menu(SelectionInfo(paths), text)
            self.pending = nil
            m.popUp(positioning: nil, at: NSEvent.mouseLocation, in: nil)
            let fn = self.pending
            self.pending = nil
            try fn?()
        }
    }
    @objc func pick(_ sender: Entry) { pending = sender.handler }
    @objc func choose() {
        if store.busy { return }
        let list = pickURLs(l("选择文件或文件夹", "Choose files or folders"), folder: true, multi: true)
        if !list.isEmpty { schedule(list.map { $0.path }, "") }
    }
    func menu(_ info: SelectionInfo, _ selectedText: String = "") -> NSMenu {
        let m = NSMenu()
        m.autoenablesItems = false
        let paths = info.paths
        func add(_ title: String, _ icon: String, _ parent: NSMenu, _ execute: @escaping () throws -> Void) {
            let item = Entry(title, icon, execute)
            item.target = self
            parent.addItem(item)
        }
        func sub(_ name: String, _ icon: String) -> NSMenu {
            let entry = NSMenuItem(title: name, action: nil, keyEquivalent: "")
            entry.image = NSImage(systemSymbolName: icon, accessibilityDescription: nil)
            let child = NSMenu()
            child.autoenablesItems = false
            entry.submenu = child
            m.addItem(entry)
            return child
        }
        func tool(_ t: Tool, _ menu: NSMenu, pin: Bool = false) {
            add(t.title + (t.hint.isEmpty ? "" : "…"), pin ? "star.fill" : t.symbol, menu) {
                try self.single(t, info)
            }
        }
        func sep() { m.addItem(.separator()) }
        let infoLabel =
            paths.isEmpty ? l("已选文字", "Selected text") : l("已选 \(paths.count) 项", "\(paths.count) selected")
        let label = NSMenuItem(title: "RiceClick  ·  " + infoLabel, action: nil, keyEquivalent: "")
        label.isEnabled = false
        m.addItem(label)
        if !paths.isEmpty {
            add(l("用一句话处理…", "Describe a task…"), "sparkles", m) { try self.prompt(info) }
            add(l("按剪贴板要求处理…", "Use clipboard instructions…"), "clipboard", m) { try self.clipboard(info) }
            let specials = paths.compactMap(musicFormat)
            if !specials.isEmpty {
                add(l("专用音乐格式 · 查看详情", "Proprietary formats…"), "info.circle", m) {
                    riceAlert(
                        l("部分格式不支持转码", "Some formats cannot be converted"),
                        Set(specials).sorted().joined(separator: ", ")
                            + l(
                                "\n不会处理加密音频。混选时跳过专用格式。",
                                "\nProtected audio is unsupported. These files will be skipped."))
                }
            }
            let pins = store.pins.compactMap { specs[$0] }.filter(info.suits)
            let recipes = store.recipes.filter(info.supports)
            if !pins.isEmpty || !recipes.isEmpty {
                sep()
                for t in pins.prefix(6) { tool(t, m, pin: true) }
                if pins.count > 6 {
                    let c = sub(l("更多置顶", "More pinned tools"), "star")
                    for t in pins.dropFirst(6) { tool(t, c, pin: true) }
                }
                if !recipes.isEmpty {
                    let c = sub(l("我的常用动作", "My recipes"), "square.stack.3d.up")
                    for r in recipes { add(r.name, "bolt", c) { try self.run(r, info) } }
                }
            }
            sep()
            for g in Kind.allCases {
                let items = catalog.tools.filter {
                    $0.group == g.id && !store.hidden.contains($0.op) && info.suits($0)
                }
                if items.isEmpty { continue }
                let c = sub(g.title, g.symbol)
                for t in items { tool(t, c) }
            }
            sep()
            add(l("组合操作…", "Combine actions…"), "rectangle.stack.badge.plus", m) {
                try self.run(Recipe([]), info, edit: true)
            }
            if paths.count == 1 && !info.folders && (info.supports("inspect") || info.supports("jpg")) {
                add(l("设为参考文件", "Set as reference"), "scope", m) { try self.setReference(info) }
            }
            if let sample = store.ref, info.supports(sample.step.op) {
                add(l("匹配参考参数…", "Match reference…"), "square.on.square", m) {
                    try self.run(Recipe([sample.step]), info)
                }
            }
            if paths.count > 1 && !info.folders {
                add(l("照着示例改名…", "Rename by example…"), "textformat.123", m) {
                    try self.renameByExample(info)
                }
            }
        }
        if !selectedText.isEmpty
            || (!info.folders
                && (info.supports("extract") || info.supports("ocr") || info.supports("inspect")))
        {
            let c = sub(l("问问 AI", "Ask AI"), "bubble.left.and.bubble.right")
            for action in TextAction.allCases where action.available(info, text: selectedText) {
                add(action.label, action.symbol, c) { try self.discuss(info, selectedText, action) }
            }
        }
        if !paths.isEmpty && store.keepHistory && !store.history.isEmpty {
            let c = sub(l("最近使用", "Recent runs"), "clock.arrow.circlepath")
            for h in store.history.filter({ info.supports($0.recipe) }).prefix(5) {
                add(h.recipe.short, "arrow.clockwise", c) { try self.run(h.recipe, info) }
            }
            add(l("所有历史与撤销…", "History & undo…"), "clock", c) { self.settings(.history) }
        }
        sep()
        add(l("设置…", "Settings…"), "gearshape", m) { self.settings(.general) }
        add(l("模型与密钥 · ", "Models · ") + store.profile.displayName, "key", m) { self.settings(.models) }
        add(l("退出 RiceClick", "Quit RiceClick"), "power", m) { RunLoop.main.perform { NSApp.terminate(nil) } }
        return m
    }
    func uninstall() {
        let url = Bundle.main.bundleURL
        guard url.pathExtension == "app", url.lastPathComponent == "RiceClick.app" else { return }
        let answer = riceAlert(
            l("卸载 RiceClick？", "Uninstall RiceClick?"),
            l(
                "仅将应用移至废纸篓，保留输出文件。可先在模型页清除密钥。",
                "Moves only the app to Trash. Keeps results and preferences. Remove keys in Models & Keys first if desired."
            ) + "\n" + url.path,
            [l("取消", "Cancel"), l("移至废纸篓", "Move to Trash")])
        if answer == 1 {
            do {
                try FileManager.default.trashItem(at: url, resultingItemURL: nil)
                NSApp.terminate(nil)
            } catch { errorMessage(error.localizedDescription) }
        }
    }
}
let app = NSApplication.shared
app.setActivationPolicy(.accessory)
if CommandLine.arguments.contains("--self-test") {
    try SelfTest.run()
    defaults.removePersistentDomain(forName: testingSuite)
    exit(0)
}
if CommandLine.arguments.contains("--examples") {
    defaults.set(CommandLine.arguments.contains("--en") ? "en" : "zh", forKey: "locale")
    let enc = JSONEncoder()
    enc.outputFormatting = [.prettyPrinted, .sortedKeys, .withoutEscapingSlashes]
    FileHandle.standardOutput.write(try enc.encode(exampleRecipes))
    defaults.removePersistentDomain(forName: testingSuite)
    exit(0)
}
#if DEBUG
    if CommandLine.arguments.contains("--render") {
        try MainActor.assumeIsolated { try Render.run() }
        defaults.removePersistentDomain(forName: testingSuite)
        exit(0)
    }
#endif
app.delegate = App.shared
app.run()
