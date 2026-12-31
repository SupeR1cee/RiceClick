import AppKit
import SwiftUI
import UniformTypeIdentifiers

final class SheetHost: NSObject, NSWindowDelegate {
    static let shared = SheetHost()
    func windowShouldClose(_ sender: NSWindow) -> Bool {
        NSApp.stopModal(withCode: .cancel)
        return false
    }
    func show<Content: View>(_ name: String, _ view: Content, w: CGFloat, h: CGFloat) -> Bool {
        let available = NSScreen.main?.visibleFrame ?? NSRect(x: 0, y: 0, width: 1280, height: 900)
        let width = min(w, available.width - 40)
        let height = min(h, available.height - 68)
        let panel = NSPanel(
            contentRect: NSRect(x: 0, y: 0, width: width, height: height), styleMask: [.titled, .closable],
            backing: .buffered, defer: false)
        panel.title = name
        panel.delegate = self
        panel.level = .floating
        panel.isReleasedWhenClosed = false
        panel.hidesOnDeactivate = false
        let holder = NSHostingView(
            rootView: view.background(Color(nsColor: .windowBackgroundColor))
                .environment(\.locale, Locale(identifier: english ? "en" : "zh_CN")))
        holder.sizingOptions = []
        panel.contentView = holder
        panel.setContentSize(NSSize(width: width, height: height))
        panel.center()
        activate()
        panel.makeKeyAndOrderFront(nil)
        defer {
            panel.orderOut(nil)
            panel.delegate = nil
            panel.contentView = nil
        }
        return NSApp.runModal(for: panel) == .OK
    }
}
func closeSheet(_ ok: Bool = false) { NSApp.stopModal(withCode: ok ? .OK : .cancel) }
struct Footer<Content: View>: View {
    @ViewBuilder var content: Content
    var body: some View {
        VStack(spacing: 0) {
            Divider()
            HStack(spacing: 9) { content }.controlSize(.large).padding(.horizontal, 20).padding(.vertical, 14)
        }
    }
}
struct HeroLabel: View {
    let text: String, detail: String
    var body: some View {
        HStack(spacing: 12) {
            Image(nsImage: Brand.icon).resizable().aspectRatio(contentMode: .fit).frame(width: 50, height: 50)
            VStack(alignment: .leading, spacing: 4) {
                Text(text).font(.system(size: 18, weight: .semibold))
                Text(detail).font(.callout).foregroundStyle(.secondary).lineLimit(2)
            }
            Spacer()
        }
    }
}
final class DraftBox: ObservableObject {
    @Published var draft: Recipe
    @Published var mode = 0
    @Published var question = ""
    @Published var selected = 0
    @Published var destination = ""
    init(_ r: Recipe) { draft = r }
}
struct RecipeForm: View {
    @ObservedObject var box: DraftBox
    @State var search = ""
    let info: SelectionInfo?
    var custom: Bool = false
    private func add(_ tool: Tool) { box.draft.steps.append(Step(tool.op)) }
    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            VStack(alignment: .leading, spacing: 14) {
                HeroLabel(
                    text: custom ? l("编辑常用动作", "Edit recipe") : l("安排处理步骤", "Arrange actions"),
                    detail: l(
                        "调整顺序或参数，执行前会再确认。",
                        "Adjust order and parameters. You'll review the plan before running."))
                Picker("", selection: $box.draft.sequence) {
                    Text(l("按顺序处理", "Sequential")).tag(true)
                    Text(l("分别处理原件", "Independent")).tag(false)
                }
                .labelsHidden().pickerStyle(.segmented).frame(maxWidth: 360)
                Text(
                    box.draft.sequence
                        ? l(
                            "下一步读取上一步的结果。清单、报告和 ZIP 请放最后。",
                            "Uses each step’s output. Keep reports and ZIP at the end.")
                        : l("每步单独读取原文件，分别保存结果。", "Every step reads the originals and saves its own results.")
                )
                .foregroundStyle(.secondary).font(.callout)
            }
            .padding(20)
            Divider()
            HStack(spacing: 0) {
                VStack {
                    TextField(l("搜索操作", "Filter tools"), text: $search).textFieldStyle(.roundedBorder)
                        .padding(10)
                    List {
                        ForEach(Kind.allCases) { g in
                            let list = catalog.tools.filter {
                                $0.group == g.id
                                    && (search.isEmpty || $0.zh.contains(search)
                                        || $0.en.localizedCaseInsensitiveContains(search)
                                        || $0.op.localizedCaseInsensitiveContains(search))
                            }
                            if !list.isEmpty {
                                Section(g.title) {
                                    ForEach(list) { t in
                                        Button {
                                            add(t)
                                        } label: {
                                            HStack {
                                                Image(systemName: t.symbol).frame(width: 16)
                                                    .foregroundStyle(Color.accentColor)
                                                Text(t.title).lineLimit(2)
                                                Spacer(minLength: 2)
                                                Image(systemName: "plus").font(.caption)
                                                    .foregroundStyle(.secondary)
                                            }
                                            .contentShape(Rectangle())
                                        }
                                        .buttonStyle(.plain).disabled(box.draft.steps.count >= 12)
                                    }
                                }
                            }
                        }
                    }
                    .listStyle(.sidebar)
                }
                .frame(width: 240)
                Divider()
                ScrollView {
                    if box.draft.steps.isEmpty {
                        VStack(spacing: 12) {
                            Image(systemName: "sidebar.left").font(.title).foregroundStyle(.secondary)
                            Text(l("从左侧选择操作", "Choose actions on the left")).foregroundStyle(.secondary)
                        }
                        .padding(.top, 90)
                    }
                    VStack(spacing: 10) {
                        ForEach(Array(box.draft.steps.indices), id: \.self) { i in
                            if i < box.draft.steps.count, let tool = box.draft.steps[i].tool {
                                VStack(alignment: .leading, spacing: 8) {
                                    HStack {
                                        Text(String(i + 1)).monospacedDigit().foregroundStyle(.secondary)
                                        Text(tool.title).fontWeight(.medium)
                                        Spacer()
                                        Button {
                                            box.draft.steps.swapAt(i, i - 1)
                                        } label: {
                                            Image(systemName: "arrow.up")
                                        }
                                        .disabled(i == 0).help(l("上移", "Up"))
                                        Button {
                                            box.draft.steps.swapAt(i, i + 1)
                                        } label: {
                                            Image(systemName: "arrow.down")
                                        }
                                        .disabled(i + 1 >= box.draft.steps.count).help(l("下移", "Down"))
                                        Button {
                                            box.draft.steps.remove(at: i)
                                        } label: {
                                            Image(systemName: "minus.circle")
                                        }
                                        .help(l("移除", "Remove"))
                                    }
                                    .buttonStyle(.borderless)
                                    if !tool.hint.isEmpty {
                                        Text(tool.help).foregroundStyle(.secondary).font(.callout)
                                        TextField(
                                            tool.initial,
                                            text: Binding(
                                                get: {
                                                    i < box.draft.steps.count ? box.draft.steps[i].arg : ""
                                                },
                                                set: { value in
                                                    if i < box.draft.steps.count {
                                                        box.draft.steps[i].arg = value
                                                    }
                                                })
                                        )
                                        .textFieldStyle(.roundedBorder)
                                    }
                                }
                                .padding(13).background(.background, in: RoundedRectangle(cornerRadius: 9))
                                .overlay(RoundedRectangle(cornerRadius: 9).stroke(.quaternary))
                            }
                        }
                    }
                    .padding(14)
                }
                .frame(maxWidth: .infinity)
            }
            Footer {
                Text("\(box.draft.steps.count) / 12").foregroundStyle(.secondary)
                Spacer()
                Button(l("取消", "Cancel")) { closeSheet() }.keyboardShortcut(.cancelAction)
                Button(custom ? l("保存…", "Save…") : l("预览方案", "Preview")) {
                    closeSheet(true)
                }
                .disabled(box.draft.steps.isEmpty).keyboardShortcut(.defaultAction)
            }
        }
    }
}
struct PlanReview: View {
    @ObservedObject var box: DraftBox
    var report: Object
    private var images: Object? { report["sample"] as? Object }
    var body: some View {
        VStack(spacing: 0) {
            HeroLabel(
                text: l("执行前确认", "Review actions"),
                detail: "\(report["count"] ?? 0) " + l("份文件", "files") + " · \(report["sizeLabel"] ?? "") · "
                    + (box.draft.sequence ? l("按顺序处理", "Sequential") : l("分别处理", "Independent"))
            )
            .padding(20)
            Divider()
            ScrollView {
                VStack(alignment: .leading, spacing: 14) {
                    if let p = images {
                        HStack(spacing: 14) {
                            ForEach(["before", "after"], id: \.self) { key in
                                if let encoded = p[key] as? String, let data = Data(base64Encoded: encoded),
                                    let im = NSImage(data: data)
                                {
                                    VStack(alignment: .leading, spacing: 6) {
                                        Text(
                                            key == "before"
                                                ? l("原图", "Before")
                                                : l("单步效果 · 首个样例", "Single step · First sample")
                                        )
                                        .font(.caption).foregroundStyle(.secondary)
                                        Image(nsImage: im).resizable().scaledToFit()
                                            .frame(maxWidth: .infinity).frame(height: 145)
                                    }
                                }
                            }
                        }
                        Text(p["hint"] as? String ?? "").font(.callout).foregroundStyle(.secondary)
                        Divider()
                    }
                    Text(report["msg"] as? String ?? "").lineSpacing(5).textSelection(.enabled)
                        .frame(maxWidth: .infinity, alignment: .leading)
                    Divider()
                    DisclosureGroup(l("所选来源", "Source files")) {
                        Text(((report["filenames"] as? [String]) ?? []).joined(separator: "\n"))
                            .font(.caption).foregroundStyle(.secondary)
                            .frame(maxWidth: .infinity, alignment: .leading)
                    }
                    Text(l("原件保留，结果将放进新的文件夹。", "Originals are kept. Results go in a new folder."))
                        .foregroundStyle(.secondary).font(.callout)
                    HStack {
                        Image(systemName: "folder").foregroundStyle(.blue)
                        Text(box.destination).lineLimit(2).truncationMode(.middle).textSelection(.enabled)
                        Spacer()
                        Button(l("更改…", "Change…")) { if let s = pickFolder() { box.destination = s } }
                    }
                }
                .padding(20)
            }
            Footer {
                Button(l("存为常用动作", "Save recipe")) { box.draft.saveAs() }
                Button(l("编辑…", "Edit…")) {
                    box.mode = 1
                    closeSheet(true)
                }
                Spacer()
                Button(l("取消", "Cancel")) { closeSheet() }.keyboardShortcut(.cancelAction)
                Button(l("执行", "Run")) {
                    box.mode = 0
                    closeSheet(true)
                }
                .keyboardShortcut(.defaultAction)
            }
        }
    }
}
struct Composer: View {
    @ObservedObject var box: DraftBox
    @ObservedObject var store = Store.shared
    @FocusState private var focus: Bool
    var intro: String
    var stats: String
    var suggestions: [Step]
    var body: some View {
        VStack(spacing: 0) {
            VStack(spacing: 8) {
                Image(nsImage: Brand.icon).resizable().frame(width: 60, height: 60)
                Text(l("用一句话处理", "Describe a task")).font(.headline)
                Text(stats).font(.caption).foregroundStyle(.secondary).lineLimit(2).truncationMode(.tail)
                    .multilineTextAlignment(.center).help(stats)
                if !intro.isEmpty {
                    ScrollView {
                        Text(intro).font(.callout).foregroundStyle(.blue).textSelection(.enabled)
                            .frame(maxWidth: .infinity, alignment: .leading)
                    }
                    .frame(height: 58)
                }
                ZStack(alignment: .topLeading) {
                    if box.question.isEmpty {
                        Text(
                            l(
                                "把封面转成 JPG，宽度 900，再压到 500 KB。",
                                "Convert to JPG, width 900, compress to 500 KB.")
                        )
                        .foregroundStyle(.tertiary).padding(.horizontal, 10).padding(.vertical, 7)
                    }
                    TextEditor(text: $box.question).font(.system(size: 13)).scrollContentBackground(.hidden)
                        .padding(5).focused($focus)
                }
                .frame(width: 281, height: 196)
                .background(Color(nsColor: .textBackgroundColor), in: RoundedRectangle(cornerRadius: 6))
                .overlay(
                    RoundedRectangle(cornerRadius: 6)
                        .stroke(
                            focus ? Color.accentColor.opacity(0.65) : Color.gray.opacity(0.25),
                            lineWidth: focus ? 2 : 1))
                HStack(spacing: 5) {
                    ForEach(Array(suggestions.prefix(2)), id: \.op) { s in
                        Button(s.title) {
                            box.draft = Recipe([s])
                            box.mode = 1
                            closeSheet(true)
                        }
                        .controlSize(.small).lineLimit(1)
                    }
                    if !store.history.isEmpty {
                        Menu(l("最近", "Recent")) {
                            ForEach(store.history.prefix(6)) { record in
                                Button(record.recipe.short) {
                                    box.draft = record.recipe
                                    box.mode = 2
                                    closeSheet(true)
                                }
                            }
                        }
                        .fixedSize().controlSize(.small)
                    }
                }
                Text(
                    l("优先本机处理，联网前确认。按 ⌘ 回车继续。", "Local first. Confirm before sending. ⌘ Return to continue.")
                )
                .font(.caption2).foregroundStyle(.secondary)
            }
            .frame(maxWidth: .infinity, maxHeight: .infinity).padding(.horizontal, 17)
            Footer {
                Menu {
                    ForEach(Profile.presets.indices, id: \.self) { i in
                        Button(store.profileAt(i).displayName) { store.modelIndex = i }
                    }
                } label: {
                    Text(store.profile.displayName).lineLimit(1)
                }
                .frame(maxWidth: 133).controlSize(.small)
                Spacer()
                Button(l("取消", "Cancel")) { closeSheet() }.keyboardShortcut(.cancelAction)
                Button(l("继续", "Continue")) {
                    box.mode = 0
                    closeSheet(true)
                }
                .disabled(box.question.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                .keyboardShortcut(.return, modifiers: .command).buttonStyle(.borderedProminent)
            }
        }
        .onAppear { focus = true }
    }
}
