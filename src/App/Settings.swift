import AppKit
import SwiftUI

func deferred(_ task: @escaping () throws -> Void) {
    RunLoop.main.perform { activeTask(task) }
}
struct GroupPanel<Content: View>: View {
    @ViewBuilder var content: Content
    var body: some View {
        VStack(alignment: .leading, spacing: 12) { content }
            .padding(16).frame(maxWidth: .infinity, alignment: .leading)
            .background(Color(nsColor: .controlBackgroundColor), in: RoundedRectangle(cornerRadius: 11))
            .overlay(RoundedRectangle(cornerRadius: 11).strokeBorder(.quaternary))
    }
}
struct SmallHelp: View {
    var text: String
    init(_ value: String) { text = value }
    var body: some View {
        Text(text).font(.callout).foregroundStyle(.secondary).lineSpacing(2)
            .fixedSize(horizontal: false, vertical: true).frame(maxWidth: .infinity, alignment: .leading)
    }
}
struct MenuRow<Content: View>: View {
    let title: String, symbol: String
    @ViewBuilder var content: Content
    var body: some View {
        HStack(spacing: 9) {
            Image(systemName: symbol).foregroundStyle(.secondary).frame(width: 18)
            Text(title)
            Spacer(minLength: 6)
            content
        }
    }
}
struct SettingsView: View {
    @ObservedObject var store: Store
    @State var search = ""
    @State var showExamples = true
    @State var filter: Kind? = nil
    var body: some View {
        HStack(spacing: 0) {
            VStack(alignment: .leading, spacing: 4) {
                HStack(spacing: 9) {
                    Image(nsImage: Brand.icon).resizable().frame(width: 43, height: 43)
                    VStack(alignment: .leading, spacing: 1) {
                        Text("RiceClick").font(.system(size: 18, weight: .semibold))
                        Text(l("米粒右键", "Finder tools")).foregroundStyle(.secondary).font(.caption)
                    }
                }
                .padding(.bottom, 22).padding(.leading, 7)
                ForEach(Page.allCases) { p in
                    Button {
                        store.page = p
                    } label: {
                        HStack(spacing: 9) {
                            Image(systemName: p.icon).symbolRenderingMode(.hierarchical)
                                .font(.system(size: 15, weight: .medium)).frame(width: 21)
                            Text(p.title)
                                .font(.system(size: 13, weight: store.page == p ? .semibold : .regular))
                                .lineLimit(1).minimumScaleFactor(0.86)
                            Spacer()
                            if p == .recipes && !store.recipes.isEmpty {
                                Text(String(store.recipes.count)).font(.caption).monospacedDigit()
                            }
                        }
                        .padding(.horizontal, 10).frame(height: 35)
                        .foregroundStyle(store.page == p ? Color.accentColor : Color.primary)
                        .background(
                            store.page == p ? Color.accentColor.opacity(0.13) : .clear,
                            in: RoundedRectangle(cornerRadius: 7)
                        )
                        .contentShape(Rectangle())
                    }
                    .buttonStyle(.plain)
                }
                Spacer()
                Divider().padding(.bottom, 10)
                HStack(spacing: 6) {
                    Image(systemName: "globe").foregroundStyle(.secondary)
                    Picker(l("界面语言", "Language"), selection: $store.language) {
                        Text("简体中文").tag("zh")
                        Text("English").tag("en")
                    }
                    .labelsHidden().pickerStyle(.menu).controlSize(.regular)
                }
                .padding(.horizontal, 6)
            }
            .padding(.horizontal, 12).padding(.vertical, 22)
            .frame(width: 195).background(.regularMaterial)
            Divider()
            VStack(spacing: 0) {
                HStack {
                    Text(store.page.title).font(.system(size: 21, weight: .semibold))
                    Spacer()
                    if store.page != .models {
                        Button {
                            RunLoop.main.perform { App.shared.choose() }
                        } label: {
                            Label(l("选文件试试", "Choose files"), systemImage: "folder.badge.plus")
                                .labelStyle(.titleAndIcon)
                        }
                        .disabled(store.busy).controlSize(.regular)
                    }
                }
                .padding(.horizontal, 26).frame(height: 66)
                Divider()
                ScrollView {
                    VStack(alignment: .leading, spacing: 16) {
                        switch store.page {
                        case .home: general
                        case .models: ModelPage(store: store)
                        case .menu: menu
                        case .history: history
                        case .recipes: recipes
                        case .privacy: privacy
                        case .about: about
                        }
                    }
                    .padding(.horizontal, 26).padding(.top, 19).padding(.bottom, 24)
                }
                .id(store.page)
            }
            .background(Color(nsColor: .windowBackgroundColor))
        }
        .environment(\.locale, Locale(identifier: store.language == "zh" ? "zh_CN" : "en"))
        .onChange(of: store.language) { _, _ in App.shared.buildMenuBar() }
        .onDrop(of: ["public.file-url"], isTargeted: nil) { items in
            let group = DispatchGroup()
            let array = URLBag()
            for provider in items {
                group.enter()
                provider.loadDataRepresentation(forTypeIdentifier: "public.file-url") { data, _ in
                    defer { group.leave() }
                    if let data = data, let url = URL(dataRepresentation: data, relativeTo: nil),
                        url.isFileURL
                    {
                        array.add(url.path)
                    }
                }
            }
            group.notify(queue: .main) { if !array.paths.isEmpty { App.shared.begin(array.paths, "") } }
            return true
        }
    }
    private var general: some View {
        Group {
            HStack(alignment: .center, spacing: 18) {
                VStack(alignment: .leading, spacing: 8) {
                    Text(l("从访达右键开始", "Start in Finder")).font(.system(size: 18, weight: .semibold))
                    Text(
                        l(
                            "选中文件，右键点「RiceClick 米粒右键」。\n也可以把文件拖到这个窗口。",
                            "Select files, right-click and look for RiceClick in Services. You can also drop files here."
                        )
                    )
                    .font(.callout).lineSpacing(3).fixedSize(horizontal: false, vertical: true)
                    Button(l("看看有哪些工具", "Browse tools")) { store.page = .menu }
                        .buttonStyle(.link).padding(.top, 2)
                }
                Spacer()
                Image(nsImage: Brand.icon).resizable().aspectRatio(contentMode: .fit)
                    .frame(width: 102, height: 102).accessibilityHidden(true)
            }
            .padding(.horizontal, 20).padding(.vertical, 16)
            .background(Color.accentColor.opacity(0.085), in: RoundedRectangle(cornerRadius: 12))
            GroupPanel {
                MenuRow(title: l("保存到", "Save results"), symbol: "folder") {
                    Picker("", selection: $store.outputStyle) {
                        Text(l("原文件旁", "Next to originals")).tag(0)
                        Text(l("固定位置", "Choose once")).tag(1)
                        Text(l("每次询问", "Ask every time")).tag(2)
                    }
                    .labelsHidden().frame(maxWidth: 220)
                }
                if store.outputStyle == 1 {
                    HStack {
                        Text(store.location.isEmpty ? l("尚未选择", "Not selected") : store.location)
                            .foregroundStyle(.secondary).lineLimit(1).truncationMode(.middle)
                        Spacer()
                        Button(l("选择…", "Choose…")) {
                            if let folder = pickFolder() { store.location = folder }
                        }
                    }
                }
                Divider()
                MenuRow(title: l("结果文件夹名称", "Output folder label"), symbol: "tag") {
                    TextField(l("可选", "Optional"), text: $store.folderName).textFieldStyle(.roundedBorder)
                        .frame(width: 176)
                }
                SmallHelp(
                    l(
                        "每次新建 RiceClick-名称-时间 文件夹，原文件保留。",
                        "Each run creates a new RiceClick folder with a timestamp. Originals stay in place."))
            }
            GroupPanel {
                MenuRow(title: l("显示处理前后对比", "Show image comparisons"), symbol: "rectangle.on.rectangle") {
                    Toggle("", isOn: $store.showPreview).labelsHidden().toggleStyle(.switch)
                        .controlSize(.small)
                }
                Divider()
                MenuRow(title: l("推荐适合所选文件的操作", "Suggest actions for the selection"), symbol: "sparkles") {
                    Toggle("", isOn: $store.suggestions).labelsHidden().toggleStyle(.switch)
                        .controlSize(.small)
                }
            }
            HStack(spacing: 7) {
                Image(systemName: "externaldrive.badge.checkmark").foregroundStyle(.secondary)
                SmallHelp(
                    l(
                        "\(catalog.tools.count) 项本机工具，无需密钥。AI 联网前会询问。",
                        "\(catalog.tools.count) local actions work without a key. You approve AI requests."))
            }
        }
    }
    private var menu: some View {
        Group {
            HStack {
                TextField(l("搜索工具名称", "Filter tools"), text: $search).textFieldStyle(.roundedBorder)
                Button(l("恢复默认", "Reset")) {
                    store.hidden = []
                    store.pins = []
                }
            }
            ScrollView(.horizontal, showsIndicators: false) {
                HStack(spacing: 6) {
                    Button(l("全部", "All")) { filter = nil }
                        .foregroundStyle(filter == nil ? Color.accentColor : .secondary)
                    ForEach(Kind.allCases) { group in
                        Button(group.title) { filter = group }
                            .foregroundStyle(filter == group ? Color.accentColor : .secondary)
                    }
                }
                .buttonStyle(.borderless)
            }
            SmallHelp(
                l(
                    "勾选要显示的工具。点星号将常用工具固定到菜单顶部。",
                    "Tick visible tools. Star frequently used tools to pin them at the top."))
            let matching = catalog.tools.filter { t in
                (filter == nil || filter?.id == t.group)
                    && (search.isEmpty || t.en.localizedCaseInsensitiveContains(search)
                        || t.zh.contains(search) || t.op.contains(search.lowercased()))
            }
            if matching.isEmpty { SmallHelp(l("没有匹配的工具", "No matching tools")) }
            ForEach(Kind.allCases) { group in
                let subset = matching.filter { $0.group == group.id }
                if !subset.isEmpty {
                    Text(group.title).font(.headline)
                    GroupPanel {
                        ForEach(subset) { item in
                            HStack {
                                Toggle(
                                    "",
                                    isOn: Binding(
                                        get: { !store.hidden.contains(item.op) },
                                        set: { on in
                                            if on {
                                                store.hidden.remove(item.op)
                                            } else {
                                                store.hidden.insert(item.op)
                                                store.pins.removeAll { $0 == item.op }
                                            }
                                        })
                                )
                                .labelsHidden().accessibilityLabel(item.title)
                                Image(systemName: item.symbol).frame(width: 22).foregroundStyle(.secondary)
                                Text(item.title)
                                Spacer()
                                Button {
                                    if store.pins.contains(item.op) {
                                        store.pins.removeAll { $0 == item.op }
                                    } else {
                                        store.pins.append(item.op)
                                        store.hidden.remove(item.op)
                                    }
                                } label: {
                                    Image(systemName: store.pins.contains(item.op) ? "star.fill" : "star")
                                }
                                .buttonStyle(.borderless).accessibilityLabel(l("置顶", "Pin"))
                            }
                        }
                    }
                }
            }
        }
    }
    private var recipes: some View {
        Group {
            HStack {
                Button(l("新建动作", "New recipe")) { deferred { try App.shared.editRecipe(Recipe([])) } }
                    .buttonStyle(.borderedProminent)
                Button(l("导入…", "Import…")) {
                    deferred {
                        if let url = pickURLs(
                            l("选择 .riceclick 或 .ricebox 动作", "Select a .riceclick or .ricebox file")
                        )
                        .first {
                            try Recipe.importURL(url)
                        }
                    }
                }
            }
            SmallHelp(
                l(
                    "在右键菜单中重复使用。导入前可检查步骤，动作文件不能包含脚本。",
                    "Reuse these steps from the context menu. Imports are reviewed and cannot run scripts."))
            DisclosureGroup(isExpanded: $showExamples) {
                GroupPanel {
                    ForEach(exampleRecipes) { r in
                        HStack {
                            VStack(alignment: .leading) {
                                Text(r.name)
                                SmallHelp(r.short)
                            }
                            Button(l("添加", "Add")) { deferred { r.saveAs() } }
                        }
                    }
                }
            } label: {
                Text(l("本地动作库", "Built-in recipes")).font(.headline)
            }
            if !store.recipes.isEmpty { Text(l("我的动作", "Saved")).font(.headline) }
            ForEach(store.recipes) { r in
                GroupPanel {
                    HStack {
                        Text(r.name).font(.headline)
                        Spacer()
                        Text(r.sequence ? l("顺序", "Sequential") : l("独立", "Independent"))
                            .foregroundStyle(.secondary).font(.caption)
                    }
                    SmallHelp(r.summary)
                    HStack {
                        Button(l("选文件运行", "Run with files")) { deferred { try App.shared.repeatWith(r) } }
                        Button(l("编辑", "Edit")) { deferred { try App.shared.editRecipe(r) } }
                        Button(l("导出", "Export")) { deferred { try r.exportRecipe() } }
                        Spacer()
                        Button(l("移除", "Remove"), role: .destructive) {
                            if riceAlert(
                                l("移除这个动作？", "Remove this recipe?"), r.name,
                                [l("取消", "Cancel"), l("移除", "Remove")]) == 1
                            {
                                store.recipes.removeAll { $0.name == r.name }
                                defaults.removeObject(forKey: "saved")
                            }
                        }
                    }
                }
            }
        }
    }
    private var history: some View {
        Group {
            HStack {
                Toggle(l("记住最近 40 次操作", "Remember the last 40 runs"), isOn: historyBinding)
                Spacer()
                Button(l("清空记录", "Clear")) { if confirmClear() { store.history = [] } }
                    .disabled(store.history.isEmpty)
            }
            SmallHelp(
                l(
                    "本机保留动作参数和输出位置，不记录模型密钥或聊天内容。再次执行时请重新选文件。",
                    "Stores parameters and output locations locally, without keys or chats. Rerun on a fresh selection."
                ))
            if store.history.isEmpty { GroupPanel { Text(l("暂时没有处理记录。", "No runs yet.")) } }
            ForEach(store.history) { r in
                GroupPanel {
                    Text(r.recipe.short).font(.headline).lineLimit(2)
                    HStack {
                        Text(r.date, style: .date)
                        Text(r.date, style: .time)
                        Spacer()
                        Text("\(r.amount) " + l("个文件", "files"))
                    }
                    .foregroundStyle(.secondary)
                    Text(r.output).lineLimit(1).truncationMode(.middle).foregroundStyle(.secondary)
                        .help(r.output)
                    HStack {
                        Button(l("打开", "Open")) {
                            let url = URL(fileURLWithPath: r.output, isDirectory: true)
                            if isFolder(r.output) {
                                NSWorkspace.shared.open(url)
                            } else {
                                errorMessage(l("目录已移动", "Folder moved"))
                            }
                        }
                        Button(l("再次运行", "Reuse")) { deferred { try App.shared.repeatWith(r.recipe) } }
                        Button(l("存为动作", "Save")) { r.recipe.saveAs() }
                        Spacer()
                        Button(l("撤销…", "Undo…")) { deferred { try r.undo() } }
                            .help(l("确认后将未改变的输出移至废纸篓", "Confirm before moving unchanged results to Trash"))
                    }
                }
            }
        }
    }
    private func confirmClear() -> Bool {
        riceAlert(
            l("清空历史记录？", "Clear history?"), l("已生成的文件会保留。", "Output files are kept."),
            [l("取消", "Cancel"), l("清空", "Clear")]) == 1
    }
    private var historyBinding: Binding<Bool> {
        Binding(
            get: { store.keepHistory },
            set: { v in if v || store.history.isEmpty || confirmClear() { store.keepHistory = v } })
    }
    private var privacy: some View {
        Group {
            GroupPanel {
                Label(l("处理范围", "Processing scope"), systemImage: "folder.badge.person.crop").font(.headline)
                SmallHelp(
                    l(
                        "只读取所选文件和选定目录下的内容。跳过隐藏文件、符号链接及应用包。仅点击剪贴板命令时才会读取剪贴板。",
                        "Reads selected files and folders recursively, skipping hidden files, symbolic links and app packages. Clipboard access requires choosing a clipboard action."
                    ))
                Divider()
                Label(l("AI 请求", "AI requests"), systemImage: "lock").font(.headline)
                SmallHelp(
                    l(
                        "文件问答先在本机提取文字或媒体参数。发送前可检查发送内容和目的地址，具体收费与数据保留由所选服务商决定。密钥存放在系统钥匙串。",
                        "File Q&A extracts text or metadata locally. Review content and destination before sending. Provider fees and retention policies apply. Keys live in Keychain."
                    ))
                Divider()
                Toggle(l("保留处理历史", "Keep processing history"), isOn: historyBinding)
                SmallHelp(
                    l(
                        "历史可能包含水印和搜索词等参数。关掉后清空，仅保留你主动保存的常用动作。",
                        "History may include watermark text and search terms. Disabling it clears history but keeps your saved recipes."
                    ))
            }
            GroupPanel {
                Text(l("参考参数", "Reference settings")).font(.headline)
                SmallHelp(
                    store.ref.map { $0.label + " · " + $0.step.title + " · " + $0.step.arg }
                        ?? l(
                            "未设参考文件。右键选「设为参考文件」以记录参数，不存文件路径。",
                            "No reference. Choose Set as reference in Finder to store parameters, not file paths."
                        ))
                Button(l("清除参考参数", "Forget reference")) { store.ref = nil }.disabled(store.ref == nil)
            }
        }
    }
    private var about: some View {
        Group {
            GroupPanel {
                HeroLabel(
                    text: "RiceClick  " + version,
                    detail: l(
                        "RiceBox 旗下工具 · SupeR1cee · 米饭是菜厂 · MIT 开源",
                        "A RiceBox tool · SupeR1cee · MIT license"))
                Divider()
                SmallHelp(
                    l(
                        "GitHub 发布仓库，可填 owner/repo。未配置时不联网检查。",
                        "Use owner/repo for a GitHub release repository. If blank, no checks are sent."))
                TextField("SupeR1cee/RiceClick", text: $store.repo).textFieldStyle(.roundedBorder)
                    .onChange(of: store.repo) { _, _ in
                        store.updateURL = nil
                        store.checkStatus = ""
                    }
                Toggle(l("打开时每天最多检查一次更新", "Check once daily on launch"), isOn: $store.autoCheck)
                    .disabled(!Updates.valid(store.repo))
                HStack {
                    Button(l("检查更新", "Check now")) { Updates.check(store) }
                        .disabled(!Updates.valid(store.repo))
                    if let url = store.updateURL { Link(l("查看发布页", "View release"), destination: url) }
                }
                if !store.checkStatus.isEmpty { SmallHelp(store.checkStatus) }
            }
            GroupPanel {
                Button(l("查看使用说明", "Open user guide")) {
                    NSWorkspace.shared.open(
                        resources.appendingPathComponent(english ? "Guide.txt" : "使用说明.txt"))
                }
                Button(l("开源协议与第三方组件", "Licenses & dependencies")) {
                    NSWorkspace.shared.open(resources.appendingPathComponent("licenses", isDirectory: true))
                }
                SmallHelp(
                    l(
                        "卸载前可在「模型与密钥」移除密钥。退出后将应用移到废纸篓，结果文件会保留。",
                        "Remove keys in Models & Keys as needed. Quit and move the app to Trash. Results are kept."
                    ))
                Button(l("卸载 RiceClick…", "Uninstall RiceClick…")) { App.shared.uninstall() }
                    .disabled(store.busy)
            }
        }
    }
}
final class URLBag: @unchecked Sendable {
    private let lock = NSLock()
    private(set) var paths = [String]()
    func add(_ s: String) {
        lock.lock()
        paths.append(s)
        lock.unlock()
    }
}
var exampleRecipes: [Recipe] {
    [
        Recipe(
            [Step("jpg", "1080"), Step("compress", "500"), Step("names", "Cover_{n}"), Step("list")],
            name: l("投稿配图", "Prepare images")),
        Recipe(
            [Step("inspect"), Step("cover", "0"), Step("contact", "9")], name: l("视频交付检查", "Video delivery"),
            sequence: false),
        Recipe([Step("sort"), Step("zip")], name: l("分类打包", "Sort and pack")),
        Recipe(
            [Step("private"), Step("mask"), Step("compress", "600")],
            name: l("截图隐私检查 · 输出后请复核", "Redact screenshots · verify output")),
        Recipe([Step("pdfpng", "1600"), Step("ocr")], name: l("扫描 PDF 提取文字", "OCR scanned PDF")),
        Recipe(
            [Step("join", "vertical"), Step("compress", "1000")], name: l("长图拼接和压缩", "Stitch and compress")),
        Recipe(
            [Step("denoise", "10"), Step("norm", "-16"), Step("m4a")],
            name: l("录音降噪与转码", "Clean and encode audio")),
        Recipe(
            [Step("inspect"), Step("srt", "auto"), Step("mp3")],
            name: l("字幕、音轨和媒体报告", "Subtitles, audio & report"), sequence: false),
        Recipe(
            [Step("names", "{shot}_{n}"), Step("zip")], name: l("按拍摄日编号打包", "Photo archive by capture date")),
        Recipe(
            [Step("list"), Step("dupes"), Step("sizes")], name: l("目录体检", "Folder health check"),
            sequence: false),
    ]
}
