import AppKit
import SwiftUI

// The content view starts below the title bar. AppKit must draw its own background
// there, even when the area behind the SwiftUI content uses a visual effect.
enum RiceWindows {
    static func settings(size: NSSize = NSSize(width: 898, height: 655)) -> NSWindow {
        let window = NSWindow(
            contentRect: NSRect(origin: .zero, size: size),
            styleMask: [.titled, .closable, .miniaturizable, .resizable], backing: .buffered, defer: false)
        configure(window, title: "RiceClick")
        return window
    }

    static func task(_ title: String, size: NSSize) -> NSPanel {
        let panel = NSPanel(
            contentRect: NSRect(origin: .zero, size: size), styleMask: [.titled, .closable],
            backing: .buffered, defer: false)
        configure(panel, title: title)
        return panel
    }

    private static func configure(_ window: NSWindow, title: String) {
        window.title = title
        window.isReleasedWhenClosed = false
        window.backgroundColor = .windowBackgroundColor
        window.isOpaque = true
        window.titleVisibility = .visible
        window.titlebarAppearsTransparent = false
    }
}

// AppKit supplies the content blur. SwiftUI draws the tint without reading screen pixels.
struct MacMaterial: NSViewRepresentable {
    func makeNSView(context: Context) -> NSVisualEffectView {
        let effect = NSVisualEffectView()
        effect.blendingMode = .behindWindow
        effect.material = .underWindowBackground
        effect.state = .followsWindowActiveState
        return effect
    }
    func updateNSView(_ nsView: NSVisualEffectView, context: Context) {}
}
struct RiceBackdrop: View {
    @ObservedObject var store = Store.shared
    @Environment(\.colorScheme) private var scheme
    @Environment(\.accessibilityReduceTransparency) private var reduced
    var body: some View {
        ZStack {
            if store.glass && !reduced {
                MacMaterial()
                Color(nsColor: .windowBackgroundColor).opacity(scheme == .dark ? 0.75 : 0.64)
                LinearGradient(
                    colors: [
                        Color(red: 0.53, green: 0.73, blue: 1).opacity(0.34),
                        Color(red: 0.78, green: 0.91, blue: 1).opacity(0.18),
                        Color(red: 0.7, green: 0.62, blue: 1).opacity(0.27),
                    ],
                    startPoint: .topLeading, endPoint: .bottomTrailing)
                RadialGradient(
                    colors: [Color.cyan.opacity(0.24), Color.cyan.opacity(0)],
                    center: UnitPoint(x: 0.93, y: 0.07), startRadius: 16, endRadius: 355)
                RadialGradient(
                    colors: [Color.indigo.opacity(0.12), Color.indigo.opacity(0)], center: .center,
                    startRadius: 15, endRadius: 330)
                RadialGradient(
                    colors: [Color.white.opacity(scheme == .dark ? 0.02 : 0.51), Color.white.opacity(0)],
                    center: UnitPoint(x: 0.35, y: 1), startRadius: 5, endRadius: 330)
            } else {
                Color(nsColor: .windowBackgroundColor)
            }
        }
        .ignoresSafeArea().allowsHitTesting(false)
    }
}
struct RiceSurface: ViewModifier {
    var radius: CGFloat
    var hero: Bool
    @ObservedObject var store = Store.shared
    @Environment(\.colorScheme) private var scheme
    @Environment(\.accessibilityReduceTransparency) private var reduced
    func body(content: Content) -> some View {
        let glass = store.glass && !reduced
        let dark = scheme == .dark
        let shape = RoundedRectangle(cornerRadius: radius, style: .continuous)
        let fill = Color(nsColor: .controlBackgroundColor)
        content.background {
            if glass {
                shape.fill(.ultraThinMaterial)
                shape.fill(
                    LinearGradient(
                        colors: [fill.opacity(hero ? 0.30 : 0.54), fill.opacity(hero ? 0.04 : 0.33)],
                        startPoint: .topLeading, endPoint: .bottomTrailing))
                if hero {
                    shape.fill(
                        LinearGradient(
                            colors: [Color.blue.opacity(0.04), Color.cyan.opacity(0.12)],
                            startPoint: .leading, endPoint: .trailing))
                }
            } else {
                shape.fill(fill)
            }
        }
        .overlay(
            shape.strokeBorder(
                glass ? Color.white.opacity(dark ? 0.16 : 0.8) : Color.secondary.opacity(0.20), lineWidth: 0.9
            )
            .allowsHitTesting(false)
        )
        .shadow(color: Color.blue.opacity(glass ? 0.035 : 0), radius: 6, y: 2)
    }
}
extension View {
    func riceSurface(_ radius: CGFloat = 15, hero: Bool = false) -> some View {
        modifier(RiceSurface(radius: radius, hero: hero))
    }
}
struct RiceLanguageControl: View {
    @ObservedObject var store: Store
    @Namespace private var pill
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    var body: some View {
        HStack(spacing: 0) {
            ForEach(["zh", "en"], id: \.self) { id in
                let active = id == store.language
                Button {
                    withAnimation(reduceMotion ? nil : .easeOut(duration: 0.18)) { store.language = id }
                } label: {
                    Text(id == "zh" ? "简体中文" : "English")
                        .font(.system(size: 12.5, weight: active ? .semibold : .medium))
                        .foregroundStyle(active ? Color.accentColor : Color.primary.opacity(0.75))
                        .frame(maxWidth: .infinity, minHeight: 29)
                        .background {
                            if active {
                                Capsule().fill(Color(nsColor: .controlBackgroundColor))
                                    .shadow(color: Color.black.opacity(0.09), radius: 2, y: 1)
                                    .matchedGeometryEffect(id: "selection", in: pill)
                            }
                        }
                        .contentShape(Capsule())
                }
                .buttonStyle(.plain).accessibilityAddTraits(active ? [.isSelected] : [])
            }
        }
        .padding(3).background(Capsule().fill(Color.secondary.opacity(0.115)))
        .overlay(Capsule().strokeBorder(Color.secondary.opacity(0.14)))
        .accessibilityElement(children: .contain).accessibilityLabel(l("界面语言", "Language"))
    }
}
struct HomeTile: View {
    let op: String
    let title: String
    let caption: String
    let symbol: String
    let tint: Color
    @State private var hovering = false
    var body: some View {
        Button {
            deferred {
                guard let tool = specs[op] else { return }
                let selected = pickURLs(title, folder: true, multi: true)
                if !selected.isEmpty { try App.shared.single(tool, SelectionInfo(selected.map(\.path))) }
            }
        } label: {
            HStack(spacing: 10) {
                Image(systemName: symbol).font(.system(size: 17, weight: .medium)).foregroundStyle(tint)
                    .frame(width: 33, height: 33)
                    .background(tint.opacity(0.12), in: RoundedRectangle(cornerRadius: 10))
                VStack(alignment: .leading, spacing: 4) {
                    Text(title).font(.system(size: 13.5, weight: .semibold))
                    Text(caption).font(.system(size: 11.5)).foregroundStyle(.secondary)
                }
                .lineLimit(1).minimumScaleFactor(0.82)
                Spacer(minLength: 0)
            }
            .frame(maxWidth: .infinity, minHeight: 54, alignment: .leading).padding(.horizontal, 12)
            .padding(.vertical, 9)
            .riceSurface(14)
            .overlay(
                RoundedRectangle(cornerRadius: 14).strokeBorder(hovering ? tint.opacity(0.55) : Color.clear)
            )
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain).onHover { hovering = $0 }.help(specs[op]?.title ?? title)
    }
}
struct Workbench: View {
    @ObservedObject var store: Store
    var body: some View {
        VStack(alignment: .leading, spacing: 16) {
            HStack(spacing: 16) {
                VStack(alignment: .leading, spacing: 9) {
                    Text(l("把文件拖到这里", "Drop your files here")).font(.system(size: 22, weight: .semibold))
                    Text(l("图片、音视频、文档，或整个文件夹", "Images, media, documents or a folder"))
                        .foregroundStyle(.secondary).font(.system(size: 13))
                    HStack(spacing: 10) {
                        Button {
                            RunLoop.main.perform { App.shared.choose() }
                        } label: {
                            Label(l("选择文件", "Choose files"), systemImage: "plus")
                        }
                        .buttonStyle(.borderedProminent).tint(Color(red: 0.1, green: 0.38, blue: 0.87))
                        Button {
                            RunLoop.main.perform {
                                let selected = pickURLs(
                                    l("选择文件夹", "Choose folder"), folder: true, files: false, multi: true)
                                if !selected.isEmpty { App.shared.schedule(selected.map(\.path), "") }
                            }
                        } label: {
                            Label(l("选择文件夹", "Folder"), systemImage: "folder")
                        }
                    }
                    .padding(.top, 7).controlSize(.large)
                }
                Spacer(minLength: 4)
                Image(nsImage: Brand.icon).resizable().scaledToFit().frame(width: 116, height: 116)
                    .accessibilityHidden(true)
            }
            .padding(.horizontal, 24).padding(.vertical, 18).riceSurface(20, hero: true)
            HStack {
                Text(l("常用工具", "Quick tools")).font(.system(size: 16, weight: .semibold))
                Spacer()
                Button(l("查看全部 \(catalog.tools.count) 项  ›", "All \(catalog.tools.count) tools  ›")) {
                    store.page = .menu
                }
                .buttonStyle(.link)
            }
            LazyVGrid(
                columns: Array(repeating: GridItem(.flexible(minimum: 95), spacing: 10), count: 3),
                spacing: 10
            ) {
                HomeTile(
                    op: "compress", title: l("图片压缩", "Compress"), caption: l("设置文件大小上限", "Set a size limit"),
                    symbol: "photo", tint: .blue)
                HomeTile(
                    op: "ocr", title: l("图片转文字", "Recognize text"),
                    caption: l("识别中英文内容", "Chinese & English"), symbol: "text.viewfinder", tint: .purple)
                HomeTile(
                    op: "mp3", title: l("转为 MP3", "Convert to MP3"), caption: l("从音视频中提取", "Extract audio"),
                    symbol: "waveform", tint: .teal)
                HomeTile(
                    op: "inspect", title: l("视频检查", "Inspect video"),
                    caption: l("查看音轨和分辨率", "Tracks & resolution"), symbol: "play.rectangle", tint: .orange)
                HomeTile(
                    op: "merge", title: l("合并 PDF", "Merge PDFs"), caption: l("多份文档合成一份", "Combine files"),
                    symbol: "doc.on.doc", tint: .red)
                HomeTile(
                    op: "names", title: l("批量改名", "Rename files"), caption: l("按规则自动编号", "Number a batch"),
                    symbol: "textformat.123", tint: .indigo)
            }
            Button {
                deferred {
                    let urls = pickURLs(l("选择文件或文件夹", "Choose files or folders"), folder: true, multi: true)
                    if !urls.isEmpty { try App.shared.prompt(SelectionInfo(urls.map(\.path))) }
                }
            } label: {
                HStack(spacing: 12) {
                    Image(systemName: "sparkles").font(.system(size: 22)).foregroundStyle(.blue)
                    VStack(alignment: .leading, spacing: 5) {
                        Text(l("用一句话处理", "Describe a task")).font(.headline)
                        Text(l("例如，把图片压到 500 KB，再生成文件清单。", "Try “Compress to 500 KB, create a file list”."))
                            .font(.callout).foregroundStyle(.secondary)
                    }
                    Spacer()
                    Label(l("选文件开始", "Get started"), systemImage: "chevron.right")
                        .foregroundStyle(Color.accentColor).font(.callout)
                }
                .padding(15).riceSurface().contentShape(Rectangle())
            }
            .buttonStyle(.plain)
            Text(l("在访达中也能右键使用。结果另存，原件保留。", "Also available in Finder. Originals are kept.")).font(.callout)
                .foregroundStyle(.secondary)
        }
        .disabled(store.busy)
    }
}
