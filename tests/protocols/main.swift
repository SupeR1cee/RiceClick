import Foundation

let english = true
let examples: [Wire: Object] = [
    .chat: ["choices": [["message": ["content": "OK"]]]],
    .azure: ["choices": [["message": ["content": "OK"]]]],
    .gemini: ["candidates": [["content": ["parts": [["text": "OK"]]]]]],
    .claude: ["content": [["type": "text", "text": "OK"]]],
    .response: ["output": [["type": "message", "content": [["text": "OK"]]]]],
    .ollama: ["message": ["content": "OK"]],
]
var ids = Set<String>()
for var p in Profile.presets {
    if p.base.isEmpty {
        p.base =
            p.wire == .azure
            ? "https://example.invalid/openai/deployments/demo/chat/completions?api-version=2024-10-21"
            : "https://example.invalid/v1"
    }
    p.base = p.base.replacingOccurrences(of: "{WorkspaceId}", with: "demo")
    if p.model.isEmpty { p.model = "test-model" }
    let r = try p.req("system", "test", "DEMO")
    let b = try JSONSerialization.jsonObject(with: r.httpBody!) as! Object
    let s = try p.decode(JSONSerialization.data(withJSONObject: examples[p.wire]!))
    precondition(
        s == "OK" && r.httpMethod == "POST" && !b.isEmpty && !(r.url?.absoluteString.contains("DEMO") ?? true)
    )
    precondition(ids.insert(p.keyID).inserted)
    for name in [
        "http://example.org", "https://user:pass@example.org", "https://example.org/a?token=demo",
        "https://{WorkspaceId}.example.com", "file:///tmp/test",
    ] {
        var bad = p
        bad.base = name
        precondition(bad.endpoint == nil)
    }
    print(p.name, r.url!.host!)
}
print("Protocol checks OK")
if let port = ProcessInfo.processInfo.environment["RICE_TEST_PORT"] {
    for wire in Wire.allCases {
        let path: [Wire: String] = [
            .chat: "/v1", .azure: "/azure/chat/completions?api-version=test", .ollama: "/api", .claude: "/v1",
            .gemini: "/v1beta", .response: "/v1",
        ]
        let config = Profile("test", "http://127.0.0.1:" + port + path[wire]!, "case", wire)
        let answer = try Transport().call(config, system: "s", input: "u", key: "test")
        precondition(answer == "OK")
        print("Loopback OK: " + wire.rawValue)
    }
}
