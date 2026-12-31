import AppKit
import SwiftUI

struct ModelPage: View {
    @ObservedObject var store: Store
    @State var index: Int = 0
    @State var base = ""
    @State var model = ""
    @State var key = ""
    @State var wire: Wire = .chat
    @State var message = ""
    @State var isError = false
    var profile: Profile {
        Profile(
            Profile.presets[index].name, base.trimmingCharacters(in: .whitespacesAndNewlines),
            model.trimmingCharacters(in: .whitespacesAndNewlines), wire)
    }
    var valid: Bool { profile.endpoint != nil }
    var intro: String {
        if index == 1 {
            return l(
                "请把 {WorkspaceId} 和地域替换成你在百炼控制台的实际地址。", "Set the workspace ID and region from Model Studio.")
        }
        if wire == .azure {
            return l(
                "Azure 填完整的聊天端点，可含 api-version 参数。",
                "Use the full chat endpoint including api-version if needed.")
        }
        if index == 16 || index == 17 {
            return l(
                "请先启动本机服务并填写已安装的模型 ID，可留空密钥。",
                "Start the local server and enter its installed model ID. No key is needed for a local instance."
            )
        }
        return l(
            "按服务商后台填写可用的模型 ID。远程地址必须使用 HTTPS。",
            "Use a model ID available to your account. Remote endpoints require HTTPS.")
    }
    func load(_ n: Int, reset: Bool = false) {
        let p = reset ? Profile.presets[n] : store.profileAt(n)
        index = n
        base = p.base
        wire = p.wire
        model = p.model
        key = ""
        message = ""
        isError = false
    }
    func show(_ msg: String, _ err: Bool = false) {
        message = msg
        isError = err
    }
    func apply(test: Bool) {
        let p = profile
        guard p.endpoint != nil else {
            show(l("请检查地址和模型 ID。", "Check the endpoint and model."), true)
            return
        }
        let typed = key.trimmingCharacters(in: .whitespacesAndNewlines)
        if typed.rangeOfCharacter(from: .newlines) != nil {
            show(l("密钥不能含换行。", "A key cannot contain line breaks."), true)
            return
        }
        do {
            if test {
                guard
                    riceAlert(
                        l("测试连接？", "Test connection?"),
                        p.displayName + " · " + p.model + "\n" + (p.endpoint?.absoluteString ?? "") + "\n"
                            + l(
                                "将发送一条 Hello 请求，可能计费。不会发送文件。",
                                "Sends one Hello request. Charges may apply. No files will be sent."),
                        [l("测试", "Test"), l("取消", "Cancel")]) == 0
                else { return }
                let token = try typed.isEmpty ? Vault.read(p.keyID) : typed
                _ = try contact(p, "Reply OK.", "Hello", token)
                show(l("连接成功。点「保存并使用」应用此配置。", "Connection works. Save to apply this profile."))
            } else {
                if !typed.isEmpty { try Vault.set(p.keyID, typed) }
                store.save(p, index)
                key = ""
                show(
                    l(
                        "已保存。未填写密钥时会沿用当前地址原有的密钥。",
                        "Saved. Empty key fields preserve the key for this endpoint."))
            }
        } catch is CancellationError { show(l("已取消", "Cancelled")) } catch {
            show(error.localizedDescription, true)
        }
    }
    var body: some View {
        VStack(alignment: .leading, spacing: 15) {
            GroupPanel {
                MenuRow(title: l("选择服务", "Provider"), symbol: "network") {
                    Picker("", selection: Binding(get: { index }, set: { load($0) })) {
                        ForEach(Profile.presets.indices, id: \.self) { i in
                            Text(Profile.presets[i].displayName + (i == store.modelIndex ? "  ✓" : "")).tag(i)
                        }
                    }
                    .labelsHidden().frame(maxWidth: 260)
                }
                MenuRow(title: l("接口协议", "Protocol"), symbol: "link") {
                    Picker("", selection: $wire) {
                        ForEach(Wire.allCases, id: \.self) { w in Text(w.rawValue).tag(w) }
                    }
                    .labelsHidden().frame(maxWidth: 260)
                }
                Divider()
                VStack(alignment: .leading, spacing: 6) {
                    Text(l("服务地址", "API base URL")).fontWeight(.medium)
                    TextField("https://…/v1", text: $base).textFieldStyle(.roundedBorder)
                    SmallHelp(intro)
                }
                VStack(alignment: .leading, spacing: 6) {
                    Text(l("模型或接入点 ID", "Model or deployment ID")).fontWeight(.medium)
                    TextField(l("例如 deepseek-flash", "For example deepseek-flash"), text: $model)
                        .textFieldStyle(.roundedBorder)
                }
                VStack(alignment: .leading, spacing: 6) {
                    HStack {
                        Text("API Key").fontWeight(.medium)
                        Spacer()
                        Button(l("移除当前地址的密钥", "Forget this key")) {
                            if riceAlert(
                                l("从钥匙串移除密钥？", "Remove this key from Keychain?"), base,
                                [l("取消", "Cancel"), l("移除", "Remove")]) == 1
                            {
                                do {
                                    try Vault.set(profile.keyID, "")
                                    key = ""
                                    show(l("已移除", "Key removed"))
                                } catch { show(error.localizedDescription, true) }
                            }
                        }
                        .buttonStyle(.borderless).foregroundStyle(.secondary)
                    }
                    SecureField(l("留空保留已存密钥", "Leave blank to keep stored key"), text: $key)
                        .textFieldStyle(.roundedBorder)
                    SmallHelp(
                        l(
                            "密钥保存在系统钥匙串。更换协议或地址后要重新填写。",
                            "Keys are stored in Keychain for each provider, protocol and base URL."))
                }
            }
            .controlSize(.large)
            HStack {
                Button(l("恢复预设", "Defaults")) { load(index, reset: true) }
                Spacer()
                Button(l("测试连接", "Test connection")) { deferred { apply(test: true) } }.disabled(!valid)
                Button(l("保存并使用", "Save & use")) { apply(test: false) }.buttonStyle(.borderedProminent)
                    .disabled(!valid)
            }
            .controlSize(.large).disabled(store.busy)
            if !message.isEmpty {
                Text(message).font(.callout).foregroundStyle(isError ? Color.red : Color.secondary)
                    .textSelection(.enabled)
            }
            if let ep = profile.endpoint { SmallHelp(l("请求地址　", "Endpoint  ") + ep.absoluteString) }
        }
        .onAppear { load(store.modelIndex) }.onChange(of: base) { old, _ in if !old.isEmpty { key = "" } }
        .onChange(of: wire) { _, _ in key = "" }
    }
}
func contact(_ provider: Profile, _ sys: String, _ query: String, _ key: String) throws -> String {
    let reply = try Spinner()
        .run(l("等待 ", "Waiting for ") + provider.displayName + "…") { state in
            let value = try Transport()
                .call(
                    provider, system: sys, input: query, key: key,
                    register: { task in state.install { task.cancel() } })
            return ["reply": value]
        }
    return (reply["reply"] as? String) ?? ""
}

enum Updates {
    static func valid(_ text: String) -> Bool {
        let pattern = #"^[a-zA-Z0-9][a-zA-Z0-9-]{0,38}/[a-zA-Z0-9][a-zA-Z0-9_.-]{0,99}$"#
        return !text.contains("..") && text.range(of: pattern, options: .regularExpression) != nil
    }
    static func check(_ store: Store, automatic: Bool = false) {
        let repo = store.repo
        guard valid(repo), let url = URL(string: "https://api.github.com/repos/\(repo)/releases/latest")
        else { return }
        let last = defaults.double(forKey: "lastCheck")
        if automatic && (!store.autoCheck || Date().timeIntervalSince1970 - last < 86400) { return }
        defaults.set(Date().timeIntervalSince1970, forKey: "lastCheck")
        store.checkStatus = l("正在检查…", "Checking…")
        let cfg = URLSessionConfiguration.ephemeral
        cfg.httpCookieStorage = nil
        cfg.urlCredentialStorage = nil
        cfg.timeoutIntervalForRequest = 15
        let session = URLSession(configuration: cfg, delegate: Transport(), delegateQueue: nil)
        var req = URLRequest(url: url)
        req.setValue("RiceClick/" + version, forHTTPHeaderField: "User-Agent")
        session.dataTask(with: req) { d, r, e in
            defer { session.finishTasksAndInvalidate() }
            var tag: String?
            if let data = d, (r as? HTTPURLResponse)?.statusCode == 200, data.count < 5_000_000,
                let obj = try? JSONSerialization.jsonObject(with: data) as? Object,
                let t = obj["tag_name"] as? String,
                t.range(of: #"^v?\d+\.\d+\.\d+$"#, options: .regularExpression) != nil
            {
                tag = t.hasPrefix("v") ? String(t.dropFirst()) : t
            }
            let found = tag
            DispatchQueue.main.async {
                guard repo == store.repo else { return }
                guard let next = found else {
                    store.checkStatus = l(
                        "无法读取公开版本，请检查地址、网络或稍后重试。",
                        "Could not read the public release. Check the repository or try later.")
                    return
                }
                if version.compare(next, options: .numeric) == .orderedAscending {
                    store.checkStatus = l("可用新版本 ", "Available version ") + next
                    store.updateURL = URL(string: "https://github.com/" + repo + "/releases/latest")
                } else {
                    store.checkStatus = l("目前为最新版本", "Up to date")
                    store.updateURL = nil
                }
            }
        }
        .resume()
    }
}
