import AppKit
import Foundation

enum SelfTest {
    static func testUpdates() throws {
        let project = "https://github.com/SupeR1cee/RiceClick"
        let notes = "## 这次更新\n- **右键** [入口](https://example.invalid)\n- 文件整理\n## What's new\n- Read notes\n## Files\n- DMG"
        func fixture(_ tag: String, change: Object = [:]) throws -> Data {
            var value: Object = ["tag_name": tag, "html_url": project + "/releases/tag/" + tag,
                "draft": false, "prerelease": false, "body": notes,
                "assets": [["name": "RiceClick-1.1.1-macOS-universal.dmg"]]]
            value.merge(change) { _, new in new }
            return try JSONSerialization.data(withJSONObject: value)
        }
        precondition(Store.shared.autoCheck && OfficialRelease.repo == project)
        let reference = try OfficialRelease.parse(fixture("v1.10.0"), current: "1.9.12")
        precondition(reference?.latest == "1.10.0")
        precondition(reference?.changes(en: true) == ["Read notes"])
        precondition(reference?.changes(en: false) == ["右键 入口", "文件整理"])
        precondition(reference?.link.absoluteString == project + "/releases/tag/v1.10.0")
        let same = try OfficialRelease.parse(fixture("v" + version))
        let older = try OfficialRelease.parse(fixture("1.0.0"))
        precondition(same == nil && older == nil)
        for data in [
            Data("bad".utf8), try fixture("v9.0.0-beta"), try fixture("v9.0.0/../../"),
            try fixture("v9.0.0", change: ["html_url":"https://example.invalid/"]),
            try fixture("v9.0.0", change: ["draft":true]), try fixture("v9.0.0", change: ["prerelease":true]),
            try fixture("v9.0.0", change:["assets":[["name":"RiceClick-9.0.0-Windows-x64.zip"]]]),
        ] {
            do { _ = try OfficialRelease.parse(data); preconditionFailure("Invalid release accepted") }
            catch {}
        }
        precondition(Updates.allowed(URL(string: project + "/releases/download/v1.1.1/RiceClick-update.json")!))
        for text in ["http://github.com/", "https://example.invalid/", "https://github.com/untrusted/RiceClick/releases/download/v1.1.1/RiceClick-update.json", "https://release-assets.githubusercontent.com.example.invalid/"] {
            precondition(!Updates.allowed(URL(string:text)!))
        }
        print("PASS official version check, platform, bilingual release notes, safe destinations and upgrade defaults")
    }
    static func run() throws {
        try testUpdates()
        let original = Store.shared.glass
        Store.shared.glass = !original
        precondition(defaults.bool(forKey: "frostedGlass") != original)
        Store.shared.glass = original
        for key in ["compress", "ocr", "mp3", "inspect", "merge", "names"] { precondition(specs[key] != nil) }
        precondition(Set(Page.allCases.map(\.icon)).count == Page.allCases.count)
        let list = catalog.tools
        precondition(Set(list.map { $0.op }).count == list.count)
        precondition(list.allSatisfy { !$0.zh.isEmpty && !$0.en.isEmpty })
        let sample = SelectionInfo(["/example/1.png", "/example/2.png"])
        let v = SelectionInfo(["/example/1.mp4", "/example/2.mp4"])
        precondition(v.supports("mp3") && !v.supports("png") && sample.supports("png"))
        for (q, k) in [
            ("把这个音频文件转换为mp3", "mp3"), ("把QQ音乐和酷狗音乐下载的歌曲都转成MP3", "mp3"), ("m4a", "m4a"),
            ("把这个视频转成 WAV 格式", "wav"), ("convert video to mp3", "mp3"),
        ] {
            precondition(localAudioRequest(q)?.first?["op"] == k, q)
        }
        precondition(localAudioRequest("不要转MP3") == nil)
        for e in ["kgm", "NCM", "KGG", "Qmc3", "MFLAC", "mgg", "KgmA", "vpr"] {
            let name = "/demo/sample." + e
            precondition(musicFormat(name) != nil && !SelectionInfo([name]).supports("mp3"))
        }
        for (q, expect) in [
            ("转 JPG，宽度 900，再压到 500 KB", ["jpg", "compress"]), ("图片压到500KB，另外生成文件清单", ["compress", "list"]),
            ("把封面转成 JPG，宽度 900，再压到 500 KB。", ["jpg", "compress"]),
            ("Convert to JPG, width 900, compress to 500 KB.", ["jpg", "compress"]),
            ("Compress images to 500 KB", ["compress"]),
            ("remove metadata, compress to 500 KB, create a file list", ["private", "compress", "list"]),
            ("OCR scanned PDF", ["pdfpng", "ocr"]),
            ("resize photos to x", []),
        ] {
            if case .plan(let r) = localPlan(q, sample) {
                precondition(r.steps.map { $0.op } == expect)
            } else {
                precondition(expect.isEmpty, q)
            }
        }
        precondition(SelectionInfo.formatSize(1_639_215 + 1_329_296) == "2.8 MB")
        precondition(SelectionInfo.formatSize(1024) == "1.0 KB" && SelectionInfo.formatSize(0) == "0 B")
        let sampleSets: [(SelectionInfo, String)] = [
            (sample, "jpg"), (v, "inspect"),
            (SelectionInfo(["/example/v.m4a"]), "mp3"),
            (SelectionInfo(["/example/review.pdf"]), "extract"),
            (SelectionInfo(["/example/1.pdf", "/example/2.pdf"]), "merge"),
            (SelectionInfo(["/example/tab.csv"]), "xlsx"),
            (SelectionInfo(["/example/memo.txt"]), "extract"),
            (SelectionInfo(["/example/a.txt", "/example/b.png"]), "list"),
            (SelectionInfo([FileManager.default.temporaryDirectory.path]), "dupes"),
        ]
        let currentLanguage = defaults.string(forKey: "locale")
        for locale in ["zh", "en"] {
            defaults.set(locale, forKey: "locale")
            for (selection, first) in sampleSets {
                guard case .plan(let recipe) = localPlan(selection.example, selection),
                    recipe.steps.first?.op == first
                else { throw Problem("Local placeholder: " + selection.example) }
            }
        }
        if let lang = currentLanguage {
            defaults.set(lang, forKey: "locale")
        } else {
            defaults.removeObject(forKey: "locale")
        }
        let output = try worker(["mode": "catalog"])
        precondition(output["count"] as? Int == list.count)
        let fake = NSPasteboard.withUniqueName()
        defer { fake.releaseGlobally() }
        fake.writeObjects(sample.paths.map { NSURL(fileURLWithPath: $0) })
        let app = App.shared
        precondition(app.readFiles(fake) == sample.paths)
        precondition(app.responds(to: NSSelectorFromString("filesIn:userData:error:")))
        let menu = app.menu(sample)
        precondition(menu.items.count > 4)
        for r in exampleRecipes {
            let data = try JSONEncoder().encode(r)
            _ = try Recipe.decodeFile(data)
        }
        guard case let .plan(full) = localPlan("把这些图片转成JPG，宽度统一1080，压缩到500KB以内，再按照拍摄日期重新命名。", sample) else {
            throw Problem("Local plan")
        }
        precondition(full.steps.map { $0.op } == ["jpg", "compress", "names"])
        let recipe = exampleRecipes[0]
        let redone = try Recipe.decodeFile(JSONEncoder().encode(recipe))
        precondition(redone == recipe)
        let hostile = Data(
            #"{"schema":1,"name":"x","steps":[{"op":"shell","arg":"pwd"}],"sequence":true}"#.utf8)
        precondition((try? Recipe.decodeFile(hostile)) == nil)
        precondition((try? parseProposal(#"{"steps":[{"op":"shell","arg":"pwd"}]}"#)) == nil)
        for invalid in [
            #"{"steps":[{"op":"jpg","arg":{"object":5}}]}"#,
            #"{"steps":[{"op":"jpg","arg":true}]}"#,
            #"{"steps":[{"op":"jpg"}],"sequence":"false"}"#,
            #"{"question":"what?","steps":[]}"#,
            #"{"steps":[{"op":"jpg","cmd":"echo"}]}"#,
        ] { precondition((try? parseProposal(invalid)) == nil) }
        let response = try parseProposal(#"{"steps":[{"op":"jpg","arg":900}]}"#)
        guard case .plan(let plan) = response, plan.steps.first?.arg == "900" else { fatalError() }
        let sampleFile = resources.appendingPathComponent("Mascot.png")
        let temp = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        try FileManager.default.createDirectory(at: temp, withIntermediateDirectories: true)
        defer { try? FileManager.default.removeItem(at: temp) }
        let req: Object = [
            "mode": "preview", "paths": [sampleFile.path], "steps": recipe.payload, "render": true,
        ]
        let preview = try worker(req)
        precondition(preview["sample"] is Object)
        var run = req
        run["mode"] = "run"
        run["sig"] = preview["sig"]
        run["parent"] = temp.path
        let final = try worker(run)
        precondition(final["generated"] as? Int == 2 && final["issues"] as? Int == 0)
        print(
            "PASS: \(list.count) local tools, Finder dispatch, typed commands, recipe round trip, preview, chained export, both language labels"
        )
    }
}
