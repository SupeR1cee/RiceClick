import AppKit
import SwiftUI

func activate() {
    NSApp.activate(ignoringOtherApps: true)
}
func errorMessage(_ msg: String) {
    _ = riceAlert(l("没有完成操作", "Action not completed"), String(msg.prefix(800)))
}
@discardableResult func riceAlert(
    _ title: String, _ detail: String = "", _ buttons: [String] = [], _ view: NSView? = nil
) -> Int {
    let a = NSAlert()
    a.icon = Brand.icon
    a.messageText = title
    a.informativeText = detail
    let items = buttons.isEmpty ? [l("好", "OK")] : buttons
    for t in items {
        let b = a.addButton(withTitle: t)
        if t == l("取消", "Cancel") || t == l("关闭", "Close") { b.keyEquivalent = "\u{1b}" }
    }
    a.accessoryView = view
    if let v = view as? NSTextField { a.window.initialFirstResponder = v }
    a.window.level = .floating
    activate()
    return a.runModal().rawValue - 1000
}
func textInput(_ title: String, _ hint: String, _ value: String = "") -> String? {
    let f = NSTextField(frame: NSRect(x: 0, y: 0, width: 365, height: 26))
    f.stringValue = value
    f.placeholderString = hint
    f.lineBreakMode = .byTruncatingMiddle
    guard riceAlert(title, hint, [l("继续", "Continue"), l("取消", "Cancel")], f) == 0 else { return nil }
    let t = f.stringValue.trimmingCharacters(in: .whitespacesAndNewlines)
    return t.isEmpty ? nil : t
}
func scrollText(_ s: String, _ height: CGFloat = 260, width: CGFloat = 435) -> NSScrollView {
    let box = NSScrollView(frame: NSRect(x: 0, y: 0, width: width, height: height))
    box.hasVerticalScroller = true
    box.borderType = .bezelBorder
    let t = NSTextView(frame: box.bounds)
    t.isEditable = false
    t.isSelectable = true
    t.isVerticallyResizable = true
    t.autoresizingMask = [.width]
    t.textContainer?.widthTracksTextView = true
    t.textContainerInset = NSSize(width: 9, height: 9)
    t.font = .systemFont(ofSize: 13)
    t.textColor = .textColor
    t.string = s
    box.documentView = t
    return box
}
func pickURLs(_ title: String, folder: Bool = false, files: Bool = true, multi: Bool = false) -> [URL] {
    let p = NSOpenPanel()
    p.title = title
    p.message = title
    p.canChooseFiles = files
    p.canChooseDirectories = folder
    p.allowsMultipleSelection = multi
    p.canCreateDirectories = folder
    p.resolvesAliases = true
    p.level = .floating
    activate()
    return p.runModal() == .OK ? p.urls : []
}
func pickFolder() -> String? {
    pickURLs(l("选择输出位置", "Select destination"), folder: true, files: false).first?.path
}
func writeText(_ value: String, name: String) {
    let panel = NSSavePanel()
    panel.nameFieldStringValue = name
    panel.level = .floating
    if panel.runModal() == .OK, let url = panel.url {
        do { try value.write(to: url, atomically: true, encoding: .utf8) } catch {
            errorMessage(error.localizedDescription)
        }
    }
}
final class TokenBox: @unchecked Sendable {
    private let lock = NSLock()
    private var cancelFn: (() -> Void)?
    private var stopped = false
    private var response: Result<Object, Error>?
    private var progress: (Double, String)?
    func install(_ fn: @escaping () -> Void) {
        lock.lock()
        let cancel = stopped
        cancelFn = fn
        lock.unlock()
        if cancel { fn() }
    }
    func cancel() {
        lock.lock()
        stopped = true
        let fn = cancelFn
        lock.unlock()
        fn?()
    }
    func finish(_ v: Result<Object, Error>) {
        lock.lock()
        response = v
        cancelFn = nil
        lock.unlock()
    }
    func read() -> (Result<Object, Error>?, Bool, (Double, String)?) {
        lock.lock()
        defer { lock.unlock() }
        return (response, stopped, progress)
    }
    func report(_ p: Double, _ title: String) {
        lock.lock()
        progress = (p, title)
        lock.unlock()
    }
}
final class Spinner: NSObject {
    let state = TokenBox()
    let panel = NSPanel(
        contentRect: NSRect(x: 0, y: 0, width: 406, height: 148), styleMask: [.titled], backing: .buffered,
        defer: false)
    let bar = NSProgressIndicator(frame: NSRect(x: 20, y: 73, width: 366, height: 14))
    let info = NSTextField(labelWithString: "")
    var button: NSButton!
    @objc func stop() {
        button.isEnabled = false
        info.stringValue = l("正在取消并清理临时文件…", "Cancelling and removing temporary files…")
        state.cancel()
    }
    func run(_ title: String, _ work: @escaping (TokenBox) throws -> Object) throws -> Object {
        let s = state
        panel.title = "RiceClick"
        panel.level = .floating
        panel.center()
        let caption = NSTextField(labelWithString: title)
        caption.font = .systemFont(ofSize: 14, weight: .semibold)
        caption.frame = NSRect(x: 20, y: 102, width: 364, height: 24)
        info.frame = NSRect(x: 20, y: 20, width: 260, height: 30)
        info.lineBreakMode = .byTruncatingMiddle
        info.textColor = .secondaryLabelColor
        info.stringValue = l("正在准备…", "Preparing…")
        button = NSButton(title: l("取消", "Cancel"), target: self, action: #selector(stop))
        button.frame = NSRect(x: 292, y: 12, width: 100, height: 36)
        button.keyEquivalent = "\u{1b}"
        bar.isIndeterminate = true
        bar.maxValue = 1
        bar.startAnimation(nil)
        for a: NSView in [caption, bar, info, button] { panel.contentView?.addSubview(a) }
        activate()
        panel.makeKeyAndOrderFront(nil)
        DispatchQueue.global(qos: .userInitiated).async { s.finish(Result { try work(s) }) }
        let modal = NSApp.beginModalSession(for: panel)
        defer {
            NSApp.endModalSession(modal)
            panel.orderOut(nil)
        }
        // This window is independent of the settings window. Pump main run loop
        // for both regular and service-triggered invocations while the worker runs.
        while true {
            let (response, stopped, p) = s.read()
            if let result = response {
                if stopped {
                    if case .success(let obj) = result, obj["out"] != nil { return obj }
                    throw CancellationError()
                }
                return try result.get()
            }
            if let v = p, !stopped {
                if v.0 > 0 {
                    bar.isIndeterminate = false
                    bar.doubleValue = min(1, v.0)
                }
                info.stringValue = v.1
            }
            if NSApp.runModalSession(modal) != .continue { s.cancel() }
            RunLoop.current.run(until: Date(timeIntervalSinceNow: 0.035))
        }
    }
}
private final class PipeBuffer: @unchecked Sendable {
    var buffer = Data()
    func handle(_ data: Data, _ token: TokenBox) {
        buffer.append(data)
        while let i = buffer.firstIndex(of: 10) {
            let line = buffer[..<i]
            buffer.removeSubrange(...i)
            if line.starts(with: Data("RICE:".utf8)),
                let obj = try? JSONSerialization.jsonObject(with: line.dropFirst(5)) as? Object,
                let label = obj["detail"] as? String, let done = obj["done"] as? Double,
                let total = obj["total"] as? Double
            {
                token.report(done / max(total, 1), label)
            }
        }
        if buffer.count > 100000 { buffer.removeAll() }
    }
}
func worker(_ data: Object, token: TokenBox = TokenBox()) throws -> Object {
    let task = Process()
    let input = Pipe()
    let out = Pipe()
    let err = Pipe()
    guard
        let executable = Bundle.main.executableURL?.deletingLastPathComponent()
            .appendingPathComponent("RiceEngine")
    else { throw Problem("RiceEngine") }
    task.executableURL = executable
    task.currentDirectoryURL = URL(fileURLWithPath: "/")
    task.environment = [
        "PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "HOME": NSHomeDirectory(), "TMPDIR": NSTemporaryDirectory(),
        "LANG": "en_US.UTF-8",
    ]
    task.standardInput = input
    task.standardOutput = out
    task.standardError = err
    var request = data
    if request["lang"] == nil { request["lang"] = english ? "en" : "zh" }
    let raw = try JSONSerialization.data(withJSONObject: request)
    let buffer = PipeBuffer()
    err.fileHandleForReading.readabilityHandler = { h in
        let v = h.availableData
        if v.isEmpty { h.readabilityHandler = nil } else { buffer.handle(v, token) }
    }
    defer { err.fileHandleForReading.readabilityHandler = nil }
    try task.run()
    token.install { if task.isRunning { task.terminate() } }
    do {
        try input.fileHandleForWriting.write(contentsOf: raw)
        try input.fileHandleForWriting.close()
    } catch {
        try? input.fileHandleForWriting.close()
        if task.isRunning { task.terminate() }
        throw error
    }
    let result = out.fileHandleForReading.readDataToEndOfFile()
    task.waitUntilExit()
    guard task.terminationStatus == 0, let obj = try? JSONSerialization.jsonObject(with: result) as? Object
    else {
        throw Problem(
            l(
                "本机处理组件未正常返回，请检查安装包和文件权限。",
                "The local worker failed. Check app installation and file permissions."))
    }
    if obj["cancelled"] as? Bool == true { throw CancellationError() }
    if let e = obj["error"] as? String { throw Problem(e) }
    return obj
}
func process(_ data: Object, _ title: String? = nil) throws -> Object {
    try Spinner().run(title ?? l("检查选中的文件…", "Checking selection…")) { try worker(data, token: $0) }
}
func activeTask(_ fn: () throws -> Void) {
    if Store.shared.busy {
        NSSound.beep()
        return
    }
    Store.shared.busy = true
    defer { Store.shared.busy = false }
    do { try fn() } catch is CancellationError {} catch { errorMessage(error.localizedDescription) }
}
extension Recipe {
    func saveAs() {
        let state = Store.shared
        guard
            let title = textInput(
                l("存为常用动作", "Save recipe"),
                l("保存步骤与参数，不保存源文件。", "Stores steps and parameters, not source files."),
                name.isEmpty ? String(short.prefix(40)) : name)
        else { return }
        var copy = self
        copy.name = title
        guard copy.valid else {
            errorMessage(l("名称最多 60 个字符。", "Use up to 60 characters."))
            return
        }
        if state.recipes.contains(where: { $0.name == title })
            && riceAlert(
                l("替换同名动作？", "Replace existing recipe?"), title, [l("替换", "Replace"), l("取消", "Cancel")]) != 0
        {
            return
        }
        state.saveRecipe(copy)
    }
    func exportRecipe() throws {
        let enc = JSONEncoder()
        enc.outputFormatting = [.prettyPrinted, .sortedKeys]
        let bytes = try enc.encode(self)
        guard let text = String(data: bytes, encoding: .utf8) else { return }
        if riceAlert(
            l("检查将分享的动作", "Review what you share"),
            l(
                "将包含规则和自定义参数，请先检查其中是否包含隐私信息。",
                "Includes parameters such as watermark text. Review for personal information."),
            [l("导出", "Export"), l("取消", "Cancel")], scrollText(text)) == 0
        {
            writeText(text, name: name.replacingOccurrences(of: "/", with: "-") + ".riceclick")
        }
    }
    static func importURL(_ url: URL) throws {
        let size = (try url.resourceValues(forKeys: [.fileSizeKey])).fileSize ?? 0
        guard size > 0 && size < 65536 else {
            throw Problem(l("动作文件为空或过大。", "Recipe is empty or too large."))
        }
        let recipe = try Recipe.decodeFile(Data(contentsOf: url))
        _ = try process(["mode": "validate", "steps": recipe.payload, "sequence": recipe.sequence])
        if riceAlert(
            l("导入动作？", "Import recipe?"),
            recipe.name + " · " + (recipe.sequence ? l("依次处理", "Sequential") : l("分别处理", "Independent")),
            [l("导入", "Import"), l("取消", "Cancel")], scrollText(recipe.summary)) == 0
        {
            recipe.saveAs()
        }
    }
}
extension Record {
    func undo() throws {
        guard
            riceAlert(
                l("把本次输出移至废纸篓？", "Move these results to Trash?"),
                output + "\n"
                    + l("会先检查结果是否变化。原文件不受影响。", "Checks for changes first. Originals are not affected."),
                [l("取消", "Cancel"), l("移至废纸篓", "Move to Trash")]) == 1
        else { return }
        _ = try process(
            ["mode": "verify", "out": output, "resultSignature": signature], l("检查输出目录…", "Checking output…"))
        try FileManager.default.trashItem(at: URL(fileURLWithPath: output), resultingItemURL: nil)
        Store.shared.history.removeAll { $0.id == self.id }
    }
}
