import CryptoKit
import Foundation
import Security

typealias Object = [String: Any]
typealias Plan = [[String: String]]
struct Problem: LocalizedError {
    let message: String
    init(_ s: String) { message = s }
    var errorDescription: String? { Profile.human(message) }
}
enum Wire: String, CaseIterable, Codable {
    case chat = "OpenAI Chat Completions"
    case response = "OpenAI Responses"
    case claude = "Anthropic Messages"
    case gemini = "Gemini generateContent"
    case ollama = "Ollama Chat"
    case azure = "Azure OpenAI Chat"
}
struct Profile: Codable {
    var name: String, base: String, model: String, wire: Wire
    init(_ n: String, _ url: String, _ m: String = "", _ w: Wire = .chat) {
        name = n
        base = url
        model = m
        wire = w
    }
    var endpoint: URL? {
        var b = base.trimmingCharacters(in: .whitespacesAndNewlines)
        while b.hasSuffix("/") { b.removeLast() }
        guard !b.contains("\\"), b.rangeOfCharacter(from: .controlCharacters) == nil,
            let url = URL(string: b), let h = url.host?.lowercased(), !h.isEmpty, url.user == nil,
            url.password == nil, url.fragment == nil, !b.contains("{"), !b.contains(" "), !b.contains("%"),
            !model.isEmpty, model.range(of: "^[A-Za-z0-9_./:@+~\\-]+$", options: .regularExpression) != nil,
            !model.contains("..")
        else { return nil }
        guard
            url.scheme == "https"
                || (url.scheme == "http" && ["127.0.0.1", "localhost", "[::1]"].contains(h))
        else { return nil }
        if wire == .azure {
            guard url.path.hasSuffix("/chat/completions"),
                url.query == nil || (url.query!.hasPrefix("api-version=") && !url.query!.contains("&"))
            else { return nil }
            return url
        }
        guard url.query == nil else { return nil }
        let tail: String
        switch wire {
        case .chat: tail = "/chat/completions"
        case .response: tail = "/responses"
        case .claude: tail = "/messages"
        case .gemini:
            tail = "/models/" + model.replacingOccurrences(of: "models/", with: "") + ":generateContent"
        case .ollama: tail = "/chat"
        default: return nil
        }
        return URL(string: b.hasSuffix(tail) ? b : b + tail)
    }
    var keyID: String {
        SHA256.hash(data: Data((name + "|" + wire.rawValue + "|" + base).utf8))
            .map { String(format: "%02x", $0) }.joined()
    }
    var local: Bool { ["127.0.0.1", "localhost", "[::1]"].contains(endpoint?.host?.lowercased() ?? "") }
    static let presets: [Profile] = [
        .init("DeepSeek", "https://api.deepseek.com", "deepseek-flash"),
        .init(
            "通义千问 · 百炼", "https://{WorkspaceId}.cn-beijing.maas.aliyuncs.com/compatible-mode/v1", "qwen-plus"),
        .init("Kimi · 月之暗面", "https://api.moonshot.cn/v1", "kimi-k2.5"),
        .init("智谱 GLM", "https://open.bigmodel.cn/api/paas/v4", "glm-4.7"),
        .init("豆包 · 火山方舟", "https://ark.cn-beijing.volces.com/api/v3"),
        .init("硅基流动", "https://api.siliconflow.cn/v1"),
        .init("MiniMax", "https://api.minimax.cn/v1"),
        .init("百度千帆", "https://qianfan.baidubce.com/v2"),
        .init("腾讯混元", "https://api.hunyuan.cloud.tencent.com/v1"),
        .init("OpenAI", "https://api.openai.com/v1", "gpt-4.1-mini", .response),
        .init("Claude", "https://api.anthropic.com/v1", "", .claude),
        .init("Gemini", "https://generativelanguage.googleapis.com/v1beta", "", .gemini),
        .init("OpenRouter", "https://openrouter.ai/api/v1"),
        .init("Groq", "https://api.groq.com/openai/v1"),
        .init("Mistral", "https://api.mistral.ai/v1", "mistral-small-latest"),
        .init("Azure OpenAI", "", "", .azure),
        .init("Ollama · 本机", "http://127.0.0.1:11434/api", "", .ollama),
        .init("LM Studio · 本机", "http://127.0.0.1:1234/v1"),
        .init("自定义 1", ""), .init("自定义 2", ""), .init("自定义 3", ""),
    ]
    func req(_ system: String, _ prompt: String, _ key: String) throws -> URLRequest {
        guard let url = endpoint else { throw Problem("请核对协议、地址和模型 ID。远程地址必须用 HTTPS，百炼请填写工作空间地址。") }
        if key.isEmpty && !local { throw Problem("尚未设置此地址的 API Key。请在模型设置中填写。") }
        var r = URLRequest(url: url, timeoutInterval: 90)
        r.httpMethod = "POST"
        r.setValue("application/json", forHTTPHeaderField: "Content-Type")
        var data: Object = ["model": model]
        let msgs = [["role": "user", "content": prompt]]
        switch wire {
        case .claude:
            r.setValue(key, forHTTPHeaderField: "x-api-key")
            r.setValue("2023-06-01", forHTTPHeaderField: "anthropic-version")
            data["max_tokens"] = 4096
            data["system"] = system
            data["messages"] = msgs
        case .gemini:
            r.setValue(key, forHTTPHeaderField: "x-goog-api-key")
            data = [
                "system_instruction": ["parts": [["text": system]]],
                "contents": [["role": "user", "parts": [["text": prompt]]]],
            ]
        case .response:
            data["input"] = prompt
            data["instructions"] = system
            data["store"] = false
        default:
            data["messages"] = [["role": "system", "content": system]] + msgs
            data["stream"] = false
            if name == "DeepSeek" { data["thinking"] = ["type": "disabled"] }
            if wire == .azure { r.setValue(key, forHTTPHeaderField: "api-key") }
        }
        if [.chat, .response, .ollama].contains(wire) && !key.isEmpty {
            r.setValue("Bearer " + key, forHTTPHeaderField: "Authorization")
        }
        r.httpBody = try JSONSerialization.data(withJSONObject: data)
        return r
    }
    func decode(_ bytes: Data) throws -> String {
        guard let obj = try JSONSerialization.jsonObject(with: bytes) as? Object else {
            throw Problem("接口没有返回 JSON")
        }
        func texts(_ items: Any?) -> String {
            ((items as? [Object]) ?? []).compactMap { $0["text"] as? String }.joined(separator: "\n")
        }
        var s: String?
        switch wire {
        case .claude: s = texts(obj["content"])
        case .response:
            s = (obj["output"] as? [Object])?.filter { ($0["type"] as? String) == "message" }
                .map { texts($0["content"]) }.joined()
        case .gemini: s = texts(((obj["candidates"] as? [Object])?.first?["content"] as? Object)?["parts"])
        case .ollama: s = (obj["message"] as? Object)?["content"] as? String
        default:
            let content = ((obj["choices"] as? [Object])?.first?["message"] as? Object)?["content"]
            s = (content as? String) ?? texts(content)
        }
        guard let clean = s?.trimmingCharacters(in: .whitespacesAndNewlines), !clean.isEmpty else {
            throw Problem("没有收到可用正文，请检查模型、接口协议或额度。")
        }
        return clean
    }
}
enum Vault {
    static func query(_ id: String) -> [String: Any] {
        [
            kSecClass as String: kSecClassGenericPassword, kSecAttrService as String: "RiceBox AI",
            kSecAttrAccount as String: id,
        ]
    }
    static func read(_ id: String) throws -> String {
        var q = query(id)
        q[kSecReturnData as String] = true
        var item: CFTypeRef?
        let e = SecItemCopyMatching(q as CFDictionary, &item)
        if e == errSecItemNotFound { return "" }
        guard e == errSecSuccess, let d = item as? Data, let k = String(data: d, encoding: .utf8) else {
            throw Problem("没有读取钥匙串的权限。")
        }
        return k
    }
    static func set(_ id: String, _ token: String) throws {
        let q = query(id)
        if token.isEmpty {
            guard [errSecSuccess, errSecItemNotFound].contains(SecItemDelete(q as CFDictionary)) else {
                throw Problem("无法移除密钥")
            }
            return
        }
        let fields = [kSecValueData as String: Data(token.utf8)] as [String: Any]
        var e = SecItemUpdate(q as CFDictionary, fields as CFDictionary)
        if e == errSecItemNotFound { e = SecItemAdd(q.merging(fields) { _, b in b } as CFDictionary, nil) }
        if e != errSecSuccess { throw Problem("钥匙串写入失败，代码 \(e)") }
    }
}
final class Transport: NSObject, URLSessionTaskDelegate, @unchecked Sendable {
    func urlSession(
        _ session: URLSession, task: URLSessionTask, willPerformHTTPRedirection response: HTTPURLResponse,
        newRequest request: URLRequest, completionHandler: @escaping (URLRequest?) -> Void
    ) { completionHandler(nil) }
    final class Box: @unchecked Sendable { var response: Result<String, Error>? }
    func call(
        _ p: Profile, system: String, input: String, key: String, register: ((URLSessionTask) -> Void)? = nil
    ) throws -> String {
        let cfg = URLSessionConfiguration.ephemeral
        cfg.urlCache = nil
        cfg.httpCookieStorage = nil
        cfg.urlCredentialStorage = nil
        let session = URLSession(configuration: cfg, delegate: self, delegateQueue: nil)
        defer { session.invalidateAndCancel() }
        let r = try p.req(system, input, key)
        let wait = DispatchSemaphore(value: 0)
        let box = Box()
        let task = session.dataTask(with: r) { d, r, e in
            defer { wait.signal() }
            box.response = Result {
                if let err = e { throw err }
                let code = (r as? HTTPURLResponse)?.statusCode ?? 0
                guard (200..<300).contains(code), let d = d else {
                    let why = [
                        400: "参数或模型不兼容", 401: "密钥无效", 403: "没有权限", 402: "请检查余额", 404: "服务地址或模型不存在",
                        429: "请求过多或额度不足",
                    ]
                    throw Problem("HTTP \(code) · " + (why[code] ?? "请求失败，请检查接入点"))
                }
                return try p.decode(d)
            }
        }
        task.resume()
        register?(task)
        guard wait.wait(timeout: .now() + 100) == .success, let result = box.response else {
            throw Problem("连接超时")
        }
        return try result.get()
    }
}
