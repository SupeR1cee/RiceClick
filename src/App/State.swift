import AppKit
import SwiftUI

let resources = Bundle.main.resourceURL!
let testingSuite = "cn.ricelab.preview." + UUID().uuidString
let defaults: UserDefaults = {
    if CommandLine.arguments.contains(where: { ["--render", "--self-test", "--examples"].contains($0) }) {
        return UserDefaults(suiteName: testingSuite)!
    }
    let prefs = UserDefaults.standard
    // Transfer only settings belonging to the former Finder utility, once.
    if Bundle.main.bundleIdentifier == "cn.ricelab.riceclick", !prefs.bool(forKey: "didImportRiceBox") {
        let old = prefs.persistentDomain(forName: "cn.ricelab.ricebox") ?? [:]
        let keys: Set<String> = [
            "locale", "keepHistory", "showPreview", "suggestions", "outputStyle", "location",
            "folderName", "hiddenTools", "pinnedTools", "recent", "recipes1", "saved", "ref1", "model",
        ]
        for (key, value) in old
        where keys.contains(key) || key.range(of: #"^model-[0-9]+$"#, options: .regularExpression) != nil {
            if prefs.object(forKey: key) == nil { prefs.set(value, forKey: key) }
        }
        if let frame = old["NSWindow Frame RiceBox Preferences"] as? String,
            prefs.string(forKey: "NSWindow Frame RiceClick Preferences") == nil
        {
            prefs.set(frame, forKey: "NSWindow Frame RiceClick Preferences")
        }
        // Releases for the future RiceBox hub must not be presented as RiceClick updates.
        prefs.set(true, forKey: "didImportRiceBox")
    }
    return prefs
}()
let version = (Bundle.main.infoDictionary?["CFBundleShortVersionString"] as? String) ?? "1.1.0"
var english: Bool {
    if let value = defaults.string(forKey: "locale") { return value == "en" }
    return !(Locale.preferredLanguages.first?.hasPrefix("zh") ?? true)
}
func l(_ zh: String, _ en: String) -> String { english ? en : zh }
func getFile<T: Decodable>(_ name: String, _ type: T.Type) -> T {
    let url = resources.appendingPathComponent(name)
    guard let data = try? Data(contentsOf: url), let model = try? JSONDecoder().decode(T.self, from: data)
    else { fatalError("Missing bundled data: " + name) }
    return model
}
let catalog = getFile("catalog.json", Catalog.self)
let specs = Dictionary(uniqueKeysWithValues: catalog.tools.map { ($0.op, $0) })
let formatGroups = getFile("music.json", [String: [String]].self)
let musicIndex = Dictionary(
    uniqueKeysWithValues: formatGroups.flatMap { service, extensions in extensions.map { ($0, service) } })
let audioOutputs = ["mp3", "m4a", "wav", "flac"]
func extname(_ p: String) -> String { (p as NSString).pathExtension.lowercased() }
func isFolder(_ s: String) -> Bool {
    var b: ObjCBool = false
    return FileManager.default.fileExists(atPath: s, isDirectory: &b) && b.boolValue
}
func musicFormat(_ path: String) -> String? {
    let ext = extname(path)
    guard let service = musicIndex[ext], !isFolder(path) else { return nil }
    let names = ["QQ 音乐": "QQ Music", "网易云音乐": "NetEase Cloud Music", "酷狗音乐": "Kugou Music"]
    return l(service, names[service] ?? service) + " (." + ext + ")"
}
func formatLabel(_ path: String) -> String {
    if isFolder(path) { return l("文件夹", "Folder") }
    if let v = musicFormat(path) { return v + l("（不支持转码）", " · cannot convert") }
    let ext = extname(path)
    return catalog.types.values.contains(where: { $0.contains(ext) }) ? ext : l("其他文件", "Other files")
}
struct Catalog: Codable {
    var types: [String: [String]]
    var tools: [Tool]
}
struct Tool: Codable, Identifiable {
    let op, group, kind, output, zh, en, icon, hint, hintEN, initial: String
    let batch: Bool
    var id: String { op }
    var title: String { l(zh, en) }
    var help: String { l(hint, hintEN) }
    func accepts(_ set: Set<String>, _ folders: Bool) -> Bool {
        if ["tree", "empty"].contains(op) { return folders }
        return folders || kind == "any" || !set.isDisjoint(with: catalog.types[kind] ?? [])
    }
    var symbol: String {
        NSImage(systemSymbolName: icon, accessibilityDescription: nil) == nil ? "square.dashed" : icon
    }
}
enum Kind: String, CaseIterable, Identifiable {
    case image, media, sound, doc, files
    var id: String { rawValue }
    var title: String {
        switch self {
        case .image: return l("图片与截图", "Images & Screenshots")
        case .media: return l("视频与字幕", "Video & Subtitles")
        case .sound: return l("音频", "Audio")
        case .doc: return l("PDF 与办公", "PDF & Office")
        case .files: return l("整理与搜索", "Files & Search")
        }
    }
    var symbol: String {
        switch self {
        case .image: return "photo"
        case .media: return "film"
        case .sound: return "waveform"
        case .doc: return "doc.richtext"
        case .files: return "folder"
        }
    }
}
struct Step: Codable, Hashable {
    var op: String
    var arg: String
    init(_ op: String, _ arg: String? = nil) {
        self.op = op
        self.arg = arg ?? specs[op]?.initial ?? ""
    }
    var tool: Tool? { specs[op] }
    var object: [String: String] { ["op": op, "arg": arg] }
    var title: String { tool?.title ?? op }
}
struct Recipe: Codable, Equatable, Identifiable {
    let schema: Int
    var name: String
    var steps: [Step]
    var sequence: Bool
    var id: String { name }
    init(_ steps: [Step], name: String = "", sequence: Bool = true) {
        schema = 1
        self.steps = steps
        self.name = name
        self.sequence = sequence
    }
    var short: String { steps.map { $0.title }.joined(separator: sequence ? " → " : " + ") }
    var summary: String {
        steps.map { $0.title + ($0.arg.isEmpty ? "" : " · " + $0.arg) }.joined(separator: "\n")
    }
    var needsLogo: Bool { steps.contains { ["vlogo", "logo"].contains($0.op) } }
    var hasPreview: Bool {
        steps.contains {
            [
                "jpg", "png", "webp", "compress", "mark", "logo", "crop", "resize", "private", "mask",
                "portrait", "cutout", "matte", "cover", "vmark", "vlogo",
            ]
            .contains($0.op)
        }
    }
    var payload: [[String: String]] { steps.map { $0.object } }
    var valid: Bool {
        schema == 1 && (1...12).contains(steps.count) && name.count <= 60
            && name.rangeOfCharacter(from: .controlCharacters) == nil
            && steps.allSatisfy {
                $0.tool != nil && $0.arg.count <= 1500
                    && $0.arg.rangeOfCharacter(from: .controlCharacters) == nil
            }
    }
    static func decodeFile(_ data: Data) throws -> Recipe {
        guard data.count < 65536, let dict = try? JSONSerialization.jsonObject(with: data) as? Object,
            Set(dict.keys) == Set(["schema", "steps", "sequence", "name"]),
            let rows = dict["steps"] as? [Object], rows.allSatisfy({ Set($0.keys) == Set(["op", "arg"]) }),
            let item = try? JSONDecoder().decode(Recipe.self, from: data), item.valid,
            !item.name.trimmingCharacters(in: .whitespaces).isEmpty
        else { throw Problem(l("无效的 RiceClick 动作文件。", "Invalid RiceClick recipe.")) }
        return item
    }
}
struct Record: Identifiable, Codable {
    var id = UUID()
    let date: Date
    let recipe: Recipe
    let output: String
    let signature: String
    let amount: Int
}
struct Reference: Codable {
    let label: String
    let step: Step
}
enum Page: Int, CaseIterable, Identifiable {
    case home, menu, recipes, history, models, general, privacy, about
    var id: Int { rawValue }
    var title: String {
        l(
            ["工作台", "右键菜单", "常用动作", "处理历史", "模型与密钥", "通用设置", "隐私与数据", "关于与更新"][rawValue],
            [
                "Home", "Context Menu", "Recipes", "History", "Models & Keys", "Settings", "Privacy",
                "About & Updates",
            ][rawValue])
    }
    var icon: String {
        [
            "house", "cursorarrow.click.2", "square.stack.3d.up", "clock.arrow.circlepath", "key",
            "slider.horizontal.3", "hand.raised", "info.circle",
        ][rawValue]
    }
}
final class Store: ObservableObject {
    static let shared = Store()
    @Published var language = english ? "en" : "zh" { didSet { defaults.set(language, forKey: "locale") } }
    @Published var page: Page = .home
    @Published var glass = defaults.object(forKey: "frostedGlass") as? Bool ?? true {
        didSet { defaults.set(glass, forKey: "frostedGlass") }
    }
    @Published var keepHistory = defaults.object(forKey: "keepHistory") as? Bool ?? true {
        didSet {
            defaults.set(keepHistory, forKey: "keepHistory")
            if !keepHistory { history = [] }
        }
    }
    @Published var showPreview = defaults.object(forKey: "showPreview") as? Bool ?? true {
        didSet { defaults.set(showPreview, forKey: "showPreview") }
    }
    @Published var suggestions = defaults.object(forKey: "suggestions") as? Bool ?? true {
        didSet { defaults.set(suggestions, forKey: "suggestions") }
    }
    @Published var outputStyle = defaults.integer(forKey: "outputStyle") {
        didSet { defaults.set(outputStyle, forKey: "outputStyle") }
    }
    @Published var location = defaults.string(forKey: "location") ?? "" {
        didSet { defaults.set(location, forKey: "location") }
    }
    @Published var folderName = defaults.string(forKey: "folderName") ?? "" {
        didSet { defaults.set(folderName, forKey: "folderName") }
    }
    @Published var repo =
        defaults.string(forKey: "repository")
        ?? (Bundle.main.infoDictionary?["RiceRepository"] as? String ?? "")
    { didSet { defaults.set(repo, forKey: "repository") } }
    @Published var autoCheck = defaults.bool(forKey: "optInCheck") {
        didSet { defaults.set(autoCheck, forKey: "optInCheck") }
    }
    @Published var hidden = Set(defaults.stringArray(forKey: "hiddenTools") ?? []) {
        didSet { defaults.set(Array(hidden), forKey: "hiddenTools") }
    }
    @Published var pins = defaults.stringArray(forKey: "pinnedTools") ?? [] {
        didSet { defaults.set(pins, forKey: "pinnedTools") }
    }
    @Published var history: [Record] = [] { didSet { remember(history, "recent") } }
    @Published var recipes: [Recipe] = [] { didSet { remember(recipes, "recipes1") } }
    @Published var ref: Reference? { didSet { remember(ref, "ref1") } }
    @Published var modelIndex = min(max(0, defaults.integer(forKey: "model")), Profile.presets.count - 1) {
        didSet { defaults.set(modelIndex, forKey: "model") }
    }
    @Published var checkStatus: String = ""
    @Published var updateURL: URL?
    @Published var busy = false
    init() {
        history = Self.read([Record].self, "recent") ?? []
        ref = Self.read(Reference.self, "ref1")
        if let items = Self.read([Recipe].self, "recipes1") {
            recipes = items.filter { $0.valid }
        } else if let saved = defaults.dictionary(forKey: "saved") as? [String: Plan] {
            recipes = saved.keys.sorted()
                .compactMap { name in
                    let item = Recipe(
                        (saved[name] ?? []).map { Step($0["op"] ?? "", $0["arg"]) }, name: name,
                        sequence: false)
                    return item.valid ? item : nil
                }
        }
        if language == "zh" { defaults.set("zh", forKey: "locale") }
    }
    static func read<T: Decodable>(_ type: T.Type, _ key: String) -> T? {
        guard let data = defaults.data(forKey: key) else { return nil }
        return try? JSONDecoder().decode(T.self, from: data)
    }
    private func remember<T: Encodable>(_ value: T, _ key: String) {
        if let data = try? JSONEncoder().encode(value) { defaults.set(data, forKey: key) }
    }
    var profile: Profile { profileAt(modelIndex) }
    func profileAt(_ i: Int) -> Profile { Self.read(Profile.self, "model-\(i)") ?? Profile.presets[i] }
    func save(_ p: Profile, _ index: Int) {
        remember(p, "model-\(index)")
        modelIndex = index
    }
    func saveRecipe(_ r: Recipe) {
        recipes.removeAll { $0.name == r.name }
        recipes.insert(r, at: 0)
        defaults.removeObject(forKey: "saved")
    }
    func addRecord(_ item: Record) {
        if keepHistory { history = [item] + Array(history.prefix(39)) }
    }
}
func localAudioRequest(_ q: String) -> Plan? {
    let text = q.folding(options: .widthInsensitive, locale: nil).lowercased()
        .components(separatedBy: .whitespacesAndNewlines).joined()
    guard text.count <= 140 else { return nil }
    let prefix =
        #"^(?:请|麻烦)?(?:帮我|给我)?(?:把|将)?(?:这些|这[个段首]|所有|选中的|选中|该)?(?:从|在)?(?:(?:qq音乐|酷狗音乐|酷狗|网易云音乐|网易云)(?:和|、|及)?)*(?:上|里|中)?(?:下载(?:下来)?的?)?"#
    let source =
        #"(?:flac|ape|wav|mp3|ogg|aac|m4a|wma|opus|文件夹|音频|视频|音乐|录音|歌曲|歌|文件|声音|音轨|格式|全部|都|批量|直接|的|里|中)*(?:转换|转码|转|改|提取|导出|另存|生成|换)?(?:成|为|到)?"#
    let output = #"[.]?(mp3|wav|m4a|flac)(?:格式|音频|文件|格式的文件|音频格式)?[。！!]?$"#
    for rule in [
        prefix + source + output,
        "^(?:convert|extract)(?:the|this|these)?(?:files?|video|audio)?(?:to|as)" + output, "^" + output,
    ] {
        if let regex = try? NSRegularExpression(pattern: rule),
            let m = regex.firstMatch(in: text, range: NSRange(text.startIndex..., in: text)),
            let range = Range(m.range(at: 1), in: text)
        {
            return [["op": String(text[range]), "arg": ""]]
        }
    }
    return nil
}
