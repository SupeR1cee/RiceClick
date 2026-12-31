#if DEBUG
    import AppKit
    import SwiftUI
    // Developer-only in-memory rendering of the actual views, with no user profiles loaded.
    enum Render {
        @MainActor static func run() throws {
            let dst = URL(fileURLWithPath: CommandLine.arguments.last!, isDirectory: true)
            try FileManager.default.createDirectory(at: dst, withIntermediateDirectories: true)
            let model = Store.shared
            func capture<V: View>(_ name: String, _ v: V, width: CGFloat = 898, height: CGFloat = 655) throws
            {
                let view = NSHostingView(rootView: v.background(RiceBackdrop()))
                view.sizingOptions = []
                view.frame = NSRect(x: 0, y: 0, width: width, height: height)
                let scene = NSWindow(
                    contentRect: view.frame, styleMask: .borderless, backing: .buffered, defer: false)
                scene.isReleasedWhenClosed = false
                scene.appearance = NSAppearance(named: .aqua)
                scene.contentView = view
                scene.contentView?.layoutSubtreeIfNeeded()
                RunLoop.current.run(until: Date(timeIntervalSinceNow: 0.14))
                let rep = NSBitmapImageRep(
                    bitmapDataPlanes: nil, pixelsWide: Int(width) * 2, pixelsHigh: Int(height) * 2,
                    bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
                    colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
                rep.size = NSSize(width: width, height: height)
                view.cacheDisplay(in: view.bounds, to: rep)
                try rep.representation(using: .png, properties: [:])!
                    .write(to: dst.appendingPathComponent(name + ".png"))
                scene.contentView = nil
            }
            for language in ["zh", "en"] {
                model.language = language
                for page in Page.allCases {
                    model.page = page
                    try capture(
                        "settings-" + language + "-" + String(page.rawValue), SettingsView(store: model))
                }
                let announcement = OfficialRelease(tag: "v1.1.1", body: """
                    ## 这次更新
                    - 打开应用时自动检查新版本，显示版本号和更新内容。
                    - Mac 新增工作台，常用工具可以直接点开。
                    - 工作台和设置加入毛玻璃效果，左下角可切换中英文。
                    ## What's new
                    - See new versions and changes when you open RiceClick.
                    - Access six favorite tools from Home.
                    - Switch languages and adjust the frosted background.
                    """)
                try capture("update-" + language, UpdateNotice(update: announcement, installed: "1.1.0"), width: 492, height: 395)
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
