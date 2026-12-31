import http.server
import json
import os
import subprocess
import tempfile
import threading


class Handler(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        q = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        p = self.path
        assert "test" in (
            self.headers.get("Authorization", "")
            + self.headers.get("x-api-key", "")
            + self.headers.get("x-goog-api-key", "")
            + self.headers.get("api-key", "")
        )
        if p == "/v1/messages":
            assert self.headers["x-api-key"] == "test" and q["system"] == "s"
            obj = {"content": [{"type": "text", "text": "OK"}]}
        elif p == "/v1beta/models/case:generateContent":
            assert self.headers["x-goog-api-key"] == "test" and q["contents"][0]["parts"][0]["text"] == "u"
            obj = {"candidates": [{"content": {"parts": [{"text": "OK"}]}}]}
        elif p == "/v1/responses":
            assert q["input"] == "u" and not q["store"]
            obj = {"output": [{"type": "message", "content": [{"text": "OK"}]}]}
        elif p == "/api/chat":
            assert q["stream"] is False
            obj = {"message": {"content": "OK"}}
        else:
            assert p in ["/v1/chat/completions", "/azure/chat/completions?api-version=test"]
            if p.startswith("/azure"):
                assert self.headers["api-key"] == "test"
            else:
                assert self.headers["Authorization"] == "Bearer test"
            assert q["messages"][1]["content"] == "u"
            obj = {"choices": [{"message": {"content": "OK"}}]}
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(obj).encode())


with tempfile.TemporaryDirectory() as d:
    target = d + "/linktest"
    subprocess.run(
        [
            "swiftc",
            "-swift-version",
            "5",
            "src/App/AI.swift",
            "src/App/Messages.swift",
            "tests/protocols/main.swift",
            "-o",
            target,
        ],
        check=True,
    )
    with http.server.HTTPServer(("127.0.0.1", 0), Handler) as h:
        threading.Thread(target=h.serve_forever, daemon=True).start()
        subprocess.run(
            [target], env={**os.environ, "RICE_TEST_PORT": str(h.server_port)}, check=True, timeout=25
        )
        h.shutdown()
