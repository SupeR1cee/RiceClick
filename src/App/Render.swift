#if DEBUG
    import AppKit
    import SwiftUI
    // Developer-only in-memory rendering of the actual views, with no user profiles loaded.
    enum Render {
        @MainActor static func run() throws {
            let dst = URL(fileURLWithPath: CommandLine.arguments.last!, isDirectory: true)
            try FileManager.default.createDirectory(at: dst, withIntermediateDirectories: true)
            let model = Store.shared
            func capture<V: View>(
                _ name: String, _ v: V, width: CGFloat = 898, height: CGFloat = 655,
                window: NSWindow? = nil, appearance: NSAppearance.Name = .aqua
            ) throws {
                let view = NSHostingView(rootView: v.background(RiceBackdrop()))
                view.sizingOptions = []
                view.frame = NSRect(x: 0, y: 0, width: width, height: height)
                let scene = window ?? NSWindow(
                    contentRect: view.frame, styleMask: .borderless, backing: .buffered, defer: false)
                scene.isReleasedWhenClosed = false
                scene.appearance = NSAppearance(named: appearance)
                scene.contentView = view
                scene.contentView?.layoutSubtreeIfNeeded()
                RunLoop.current.run(until: Date(timeIntervalSinceNow: 0.14))
                // Include AppKit's frame in the title bar checks. A content-only capture
                // cannot detect transparency above the SwiftUI background.
                let surface: NSView = window == nil ? view : (view.superview ?? view)
                if window != nil { precondition(surface.bounds.height > view.bounds.height) }
                surface.layoutSubtreeIfNeeded()
                let rep = NSBitmapImageRep(
                    bitmapDataPlanes: nil, pixelsWide: Int(surface.bounds.width) * 2,
                    pixelsHigh: Int(surface.bounds.height) * 2,
                    bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
                    colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
                rep.size = surface.bounds.size
                surface.cacheDisplay(in: surface.bounds, to: rep)
                try rep.representation(using: .png, properties: [:])!
                    .write(to: dst.appendingPathComponent(name + ".png"))
                scene.contentView = nil
            }
            model.language = "zh"
            model.page = .about
            for (suffix, appearance, glass) in [
                ("light", NSAppearance.Name.aqua, true), ("dark", .darkAqua, true), ("solid", .aqua, false),
            ] {
                model.glass = glass
                try capture("about-window-" + suffix, SettingsView(store: model),
                    window: RiceWindows.settings(), appearance: appearance)
                let size = NSSize(width: 425, height: 462)
                try capture("task-window-" + suffix,
                    Composer(box: DraftBox(exampleRecipes[0]), intro: "", stats: "1 × PNG · 1.4 MB",
                        suggestions: [Step("jpg"), Step("ocr")], example: "图片压到 500 KB"),
                    width: size.width, height: size.height,
                    window: RiceWindows.task("RiceClick", size: size), appearance: appearance)
            }
            model.glass = true
            for language in ["zh", "en"] {
                model.language = language
                for page in Page.allCases {
                    model.page = page
                    try capture(
                        "settings-" + language + "-" + String(page.rawValue), SettingsView(store: model))
                }
                let announcement = OfficialRelease(tag: "v1.1.2", body: """
                    ## 这次更新
                    - [Mac] 修复工作台和任务弹窗标题栏透出桌面的问题，保留内容区的毛玻璃。
                    - 只提醒适合当前系统的正式版本。
                    - 如果最新发布只适用于另一平台，会查找最近可用的安装包。
                    ## What's new
                    - [Mac] Restore native title bars on the main window and task dialogs.
                    - Show updates for your operating system only.
                    - Find the latest compatible installer if a release is for another platform.
                    """)
                try capture("update-" + language, UpdateNotice(update: announcement, installed: "1.1.1"), width: 492, height: 395)
                let sample = DraftBox(exampleRecipes[0])
                try capture(
                    "composer-" + language,
                    Composer(
                        box: sample, intro: "", stats: "4 × png · 8.2 MB",
                        suggestions: [Step("jpg"), Step("ocr")],
                        example: SelectionInfo(["/example/cover.png"]).example), width: 425, height: 462)
                try capture(
                    "preview-" + language,
                    PlanReview(
                        box: sample,
                        report: [
                            "count": 4, "sizeLabel": "8.2 MB", "msg": sample.draft.summary,
                            "filenames": ["cover.png", "cat.png"],
                        ]), width: 570, height: 495)
                try capture(
                    "recipe-" + language, RecipeForm(box: sample, info: nil, custom: true), width: 760,
                    height: 570)
            }
        }
    }
#endif
