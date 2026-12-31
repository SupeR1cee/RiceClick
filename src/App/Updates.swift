import AppKit
import SwiftUI

/// Only stable, official Mac releases are eligible. Remote text is never used as a URL or HTML.
struct OfficialRelease: Identifiable {
    static let project = "SupeR1cee/RiceClick"
    static let repo = "https://github.com/" + project
    static let api = URL(string: "https://api.github.com/repos/" + project + "/releases/latest")!
    static let history = URL(string: "https://api.github.com/repos/" + project + "/releases?per_page=30")!
    static let feed = URL(string: repo + "/releases/latest/download/RiceClick-update.json")!
    static let maxSize = 1_000_000
    let tag: String
    let body: String
    var id: String { tag }
    var latest: String { tag.hasPrefix("v") ? String(tag.dropFirst()) : tag }
    var link: URL { URL(string: Self.repo + "/releases/tag/" + tag)! }

    struct Envelope: Decodable {
        struct Asset: Decodable {
            let name: String
            let state: String?
            let size: Int?
        }
        let html_url: String
        let tag_name: String
        let draft: Bool
        let prerelease: Bool
        let body: String?
        let assets: [Asset]
    }
    enum Invalid: Error { case release }

    static func number(_ input: String) -> [Int]? {
        let parts = (input.hasPrefix("v") ? String(input.dropFirst()) : input)
            .split(separator: ".", omittingEmptySubsequences: false)
        guard parts.count == 3,
            parts.allSatisfy({ (1...7).contains($0.utf8.count) && $0.utf8.allSatisfy { (48...57).contains($0) } })
        else { return nil }
        return parts.compactMap { Int($0) }
    }

    enum Result {
        case current
        case available(OfficialRelease)
        case differentPlatform([Int])
    }

    static func selection(_ data: Data, current: String = version) throws -> Result {
        guard data.count <= maxSize else { throw Invalid.release }
        let info = try JSONDecoder().decode(Envelope.self, from: data)
        guard !info.draft, !info.prerelease, let old = number(current), let new = number(info.tag_name),
            info.html_url == repo + "/releases/tag/" + info.tag_name
        else { throw Invalid.release }
        guard old.lexicographicallyPrecedes(new) else { return .current }
        let candidate = OfficialRelease(tag: info.tag_name, body: info.body ?? "")
        let prefix = "riceclick-" + candidate.latest + "-macos-universal."
        let matches = info.assets.contains { item in
            let name = item.name.lowercased()
            return (name == prefix + "dmg" || name == prefix + "zip")
                && (item.state == nil || item.state == "uploaded") && (item.size ?? 1) > 0
        }
        return matches ? .available(candidate) : .differentPlatform(new)
    }

    // Inspect each entry separately. A draft or damaged listing must not hide good releases.
    static func compatible(
        in data: Data, upTo ceiling: [Int], current: String = version, fromFeed: Bool = false
    ) throws -> OfficialRelease? {
        guard data.count <= maxSize, var best = number(current) else { throw Invalid.release }
        let payload = try JSONSerialization.jsonObject(with: data)
        let entries = fromFeed
            ? (payload as? [String: Any])?["previous_platform_releases"] as? [Any]
            : payload as? [Any]
        var latest: OfficialRelease?
        for entry in (entries ?? []).prefix(30) {
            guard let object = entry as? [String: Any],
                let item = try? JSONSerialization.data(withJSONObject: object),
                case .available(let release)? = try? selection(item, current: current),
                let parts = number(release.tag), best.lexicographicallyPrecedes(parts),
                !ceiling.lexicographicallyPrecedes(parts)
            else { continue }
            latest = release
            best = parts
        }
        return latest
    }

    static func parse(_ data: Data, current: String = version) throws -> OfficialRelease? {
        switch try selection(data, current: current) {
        case .current: return nil
        case .available(let release): return release
        case .differentPlatform(let ceiling):
            return try compatible(in: data, upTo: ceiling, current: current, fromFeed: true)
        }
    }

    func changes(en: Bool) -> [String] {
        var groups = [[String](), [String](), [String]()]
        var index = 0
        for item in body.components(separatedBy: .newlines) {
            var line = item.trimmingCharacters(in: .whitespacesAndNewlines)
            if line.hasPrefix("#") {
                let title = line.trimmingCharacters(in: CharacterSet(charactersIn: "# ")).lowercased()
                    .replacingOccurrences(of: "’", with: "'")
                if ["这次更新", "更新内容", "本次更新", "版本更新", "更新说明"].contains(title) {
                    index = 1
                } else if ["what's new", "whats new", "changes", "release highlights"].contains(title) {
                    index = 2
                } else { index = 0 }
                continue
            }
            if line.isEmpty || ["<!--", "~~~", "```", "|", "![", "**["].contains(where: { line.hasPrefix($0) }) { continue }
            if groups[index].count >= 10 { continue }
            line = line.replacingOccurrences(of: #"!?(?:\[([^\]]*)\])\([^)]*\)"#, with: "$1", options: .regularExpression)
                .replacingOccurrences(of: #"https?://\S+|<[^>]*>"#, with: "", options: .regularExpression)
                .replacingOccurrences(of: #"^(?:[-*+•]|[0-9]+[.)、])\s*"#, with: "", options: .regularExpression)
                .replacingOccurrences(of: #"[\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069]"#, with: "", options: .regularExpression)
                .replacingOccurrences(of: "`", with: "")
                .replacingOccurrences(of: "**", with: "")
                .trimmingCharacters(in: .whitespacesAndNewlines)
            if line.hasPrefix("[Windows]") { continue }
            for prefix in ["[Mac]", "[macOS]"] where line.hasPrefix(prefix) {
                line = String(line.dropFirst(prefix.count)).trimmingCharacters(in: .whitespaces)
            }
            if !line.isEmpty { groups[index].append(String(line.prefix(240)) + (line.count > 240 ? "…" : "")) }
        }
        for i in (en ? [2, 1, 0] : [1, 2, 0]) where !groups[i].isEmpty { return groups[i] }
        return [en ? "See the release page for details." : "详细改动请查看本次发布说明。"]
    }
}

private final class UpdateRedirect: NSObject, URLSessionTaskDelegate, @unchecked Sendable {
    func urlSession(
        _ session: URLSession, task: URLSessionTask, willPerformHTTPRedirection response: HTTPURLResponse,
        newRequest request: URLRequest, completionHandler: @escaping (URLRequest?) -> Void
    ) {
        guard task.originalRequest?.url == OfficialRelease.feed, let target = request.url,
            Updates.allowed(target) else { completionHandler(nil); return }
        completionHandler(request)
    }
}

enum UpdateStatus: Equatable {
    case idle, checking, current, failed, available(String)
    var message: String {
        switch self {
        case .idle: return l("有新版时会显示版本号和更新内容。", "See the version and changes when an update is ready.")
        case .checking: return l("正在检查更新…", "Checking for updates…")
        case .current: return l("已是最新版本", "Up to date")
        case .failed: return l("暂时无法检查更新，请稍后重试。", "Unable to check right now. Try again later.")
        case .available(let latest): return l("发现新版本 ", "New version ") + latest
        }
    }
}

enum Updates {
    static func allowed(_ url: URL) -> Bool {
        guard url.scheme == "https", url.user == nil, url.password == nil, url.port == nil, url.fragment == nil
        else { return false }
        if ["release-assets.githubusercontent.com", "objects.githubusercontent.com"].contains(url.host ?? "") { return true }
        let parts = url.pathComponents
        return url.host == "github.com" && url.query == nil && parts.count == 7
            && parts[1] == "SupeR1cee" && parts[2] == "RiceClick" && parts[3] == "releases"
            && parts[4] == "download" && OfficialRelease.number(parts[5]) != nil
            && parts[6] == "RiceClick-update.json"
    }

    static func fetch() async throws -> OfficialRelease? {
        let cfg = URLSessionConfiguration.ephemeral
        cfg.httpCookieStorage = nil
        cfg.httpShouldSetCookies = false
        cfg.urlCredentialStorage = nil
        cfg.urlCache = nil
        cfg.requestCachePolicy = .reloadIgnoringLocalCacheData
        cfg.timeoutIntervalForRequest = 6
        cfg.timeoutIntervalForResource = 10
        let session = URLSession(configuration: cfg, delegate: UpdateRedirect(), delegateQueue: nil)
        defer { session.invalidateAndCancel() }
        func get(_ url: URL) async throws -> Data {
            var req = URLRequest(url: url)
            req.setValue("RiceClick", forHTTPHeaderField: "User-Agent")
            let accept = url == OfficialRelease.feed ? "application/octet-stream" : "application/vnd.github+json"
            req.setValue(accept, forHTTPHeaderField: "Accept")
            req.setValue("no-cache", forHTTPHeaderField: "Cache-Control")
            let (bytes, response) = try await session.bytes(for: req)
            guard (response as? HTTPURLResponse)?.statusCode == 200,
                response.expectedContentLength <= OfficialRelease.maxSize else {
                throw OfficialRelease.Invalid.release
            }
            var data = Data()
            for try await byte in bytes {
                guard data.count < OfficialRelease.maxSize else { throw OfficialRelease.Invalid.release }
                data.append(byte)
            }
            return data
        }
        return try await resolve(get)
    }

    static func resolve(_ get: (URL) async throws -> Data) async throws -> OfficialRelease? {
        var otherPlatform = false
        for url in [OfficialRelease.api, OfficialRelease.feed] {
            do {
                let data = try await get(url)
                switch try OfficialRelease.selection(data) {
                case .current: return nil
                case .available(let release): return release
                case .differentPlatform(let ceiling):
                    otherPlatform = true
                    let fromFeed = url == OfficialRelease.feed
                    let records = fromFeed ? data : try await get(OfficialRelease.history)
                    if let match = try OfficialRelease.compatible(in: records, upTo: ceiling, fromFeed: fromFeed) {
                        return match
                    }
                }
            } catch { continue }
        }
        if otherPlatform { return nil }
        throw OfficialRelease.Invalid.release
    }

    static func check(_ store: Store, automatic: Bool = false) {
        guard !automatic || store.autoCheck else { return }
        guard store.updateStatus != .checking else { return }
        store.updateStatus = .checking
        Task { @MainActor in
            do {
                guard let release = try await fetch() else { store.updateStatus = .current; return }
                store.updateStatus = .available(release.latest)
                guard !automatic || store.autoCheck else { return }
                store.pendingRelease = release
                presentIfReady(store)
            } catch { store.updateStatus = .failed }
        }
    }

    static func presentIfReady(_ store: Store) {
        guard let next = store.pendingRelease, !store.busy, store.updateNotice == nil,
            let window = App.shared.preferences, window.isVisible, window.attachedSheet == nil,
            NSApp.modalWindow == nil else { return }
        store.pendingRelease = nil
        store.updateNotice = next
    }
}

struct UpdateNotice: View {
    let update: OfficialRelease
    var installed = version
    @Environment(\.dismiss) private var dismiss
    var body: some View {
        VStack(spacing: 0) {
            HStack(spacing: 15) {
                Image(nsImage: Brand.icon).resizable().scaledToFit().frame(width: 63, height: 63)
                VStack(alignment: .leading, spacing: 4) {
                    Text(l("发现新版本", "Update available")).font(.callout.weight(.semibold)).foregroundStyle(Color.accentColor)
                    Text("RiceClick  " + update.latest).font(.system(size: 23, weight: .semibold))
                    Text(l("当前版本 ", "Installed version ") + installed).foregroundStyle(.secondary)
                }
                Spacer()
            }
            .padding(.horizontal, 24).padding(.top, 22).padding(.bottom, 17)
            VStack(alignment: .leading, spacing: 11) {
                Text(l("这次更新了什么", "What’s new")).font(.system(size: 15, weight: .semibold))
                ScrollView {
                    VStack(alignment: .leading, spacing: 10) {
                        ForEach(Array(update.changes(en: english).enumerated()), id: \.offset) { _, text in
                            HStack(alignment: .firstTextBaseline, spacing: 9) {
                                Text("•").fontWeight(.bold).foregroundStyle(Color.accentColor)
                                Text(verbatim: text).font(.system(size: 13.5)).lineSpacing(3).fixedSize(horizontal: false, vertical: true)
                            }
                            .frame(maxWidth: .infinity, alignment: .leading)
                        }
                    }
                    .textSelection(.enabled)
                }
            }
            .padding(17).riceSurface(16).padding(.horizontal, 22)
            HStack(spacing: 12) {
                Spacer()
                Button(l("稍后提醒", "Remind me later")) { dismiss() }.keyboardShortcut(.cancelAction)
                Button(l("查看下载", "View download")) {
                    dismiss()
                    NSWorkspace.shared.open(update.link)
                }.buttonStyle(.borderedProminent)
            }
            .controlSize(.large).padding(20)
        }
        .frame(width: 492, height: 395)
        .background(RiceBackdrop())
    }
}
