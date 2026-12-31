import Foundation

extension Profile {
    var displayName: String {
        if !english { return name }
        let translations = [
            "通义千问 · 百炼": "Qwen · Model Studio", "Kimi · 月之暗面": "Kimi · Moonshot", "智谱 GLM": "Zhipu GLM",
            "豆包 · 火山方舟": "Doubao · Ark", "硅基流动": "SiliconFlow", "百度千帆": "Baidu Qianfan",
            "腾讯混元": "Tencent Hunyuan",
            "Ollama · 本机": "Ollama · Local", "LM Studio · 本机": "LM Studio · Local",
            "自定义 1": "Custom 1", "自定义 2": "Custom 2", "自定义 3": "Custom 3",
        ]
        return translations[name] ?? name
    }
    static func human(_ message: String) -> String {
        if !english { return message }
        let messages = [
            "请核对协议、地址和模型 ID。远程地址必须用 HTTPS，百炼请填写工作空间地址。":
                "Check the model ID, API base and protocol. Use HTTPS for remote endpoints. Qwen requires the workspace URL.",
            "尚未设置此地址的 API Key。请在模型设置中填写。": "Add a key for this server in Models & Keys.",
            "接口没有返回 JSON": "Invalid response format. Use a JSON endpoint.",
            "没有收到可用正文，请检查模型、接口协议或额度。": "No message was returned. Check the model, API protocol and quota.",
            "没有读取钥匙串的权限。": "Cannot access the login Keychain.",
            "无法移除密钥": "Unable to remove key",
            "钥匙串写入失败，代码": "Keychain error",
            "连接超时": "Connection timed out",
            "参数或模型不兼容": "Unsupported model or parameters",
            "密钥无效": "Invalid key",
            "没有权限": "Access denied",
            "请检查余额": "Check API balance",
            "服务地址或模型不存在": "Check the endpoint and model",
            "请求过多或额度不足": "Rate limit or insufficient quota",
            "请求失败，请检查接入点": "Request failed. Check the endpoint.",
        ]
        return messages.reduce(message) { $0.replacingOccurrences(of: $1.key, with: $1.value) }
    }
}
