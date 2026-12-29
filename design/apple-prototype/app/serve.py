"""Local-only demo. Serve the UI and route input to the pinned offline agent."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import base64
import binascii
import json
from pathlib import Path
import sys
import webbrowser
from agent import analyze_message
from agent.provider import ModelConfig
import document_scan
from ui import formats

HTML = Path(__file__).with_name("index.html").read_bytes()


def check(text):
    row = analyze_message(text, config=ModelConfig(provider="mock")).to_dict()
    if not row["is_mock"]:
        raise ValueError
    return dict(level=row["risk_level"], summary=row["summary"],
                is_mock=row["is_mock"], voice_text=row.get("voice_text", ""),
                tools=formats.tool_rows(row), evidence=formats.evidence_items(row),
                actions=formats.recommendations(row), limits=formats.limitations(row),
                guardian=formats.guardian_should_show(row))


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def setup(self):
        super().setup()
        self.connection.settimeout(12)

    def respond(self, status, data=b"", kind="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; font-src data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path != "/" or self.headers.get("Host") != self.server.host:
            return self.respond(404)
        self.respond(200, HTML, "text/html")

    def _same_origin_json(self, path):
        return (self.path == path and self.headers.get("Host") == self.server.host
                and self.headers.get("Origin") == "http://" + self.server.host
                and self.headers.get_content_type() == "application/json")

    def _document_error(self, status, message):
        body = json.dumps({"error": message}, ensure_ascii=False).encode("utf-8")
        self.respond(status, body)

    def _scan_document(self):
        if not self._same_origin_json("/scan-document"):
            return self.respond(403)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 8_000_000:
                return self.respond(413)
            body = json.loads(self.rfile.read(size))
            if not isinstance(body, dict):
                return self.respond(400)
            name = body.get("name", "文件")
            payload = body.get("data")
            if (not isinstance(name, str) or not isinstance(payload, str)
                    or not payload or len(payload) > 7_200_000):
                return self.respond(400)
            raw = base64.b64decode(payload, validate=True)
        except (ValueError, TypeError, RecursionError, binascii.Error):
            return self.respond(400)
        try:
            result = document_scan.scan_document(name, raw, check)
        except document_scan.DocumentError as exc:
            return self._document_error(exc.status, exc.message)
        except Exception:
            return self._document_error(503, "文件檢查暫時未能完成，請稍後再試。")
        self.respond(200, json.dumps(result, ensure_ascii=False).encode("utf-8"))

    def do_POST(self):
        if self.path == "/scan-document":
            return self._scan_document()
        if not self._same_origin_json("/check"):
            return self.respond(403)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 32768:
                return self.respond(413)
            text = json.loads(self.rfile.read(size))["text"]
            if not isinstance(text, str) or not text.strip() or len(text) > 2000:
                return self.respond(400)
        except (KeyError, ValueError, TypeError, RecursionError):
            return self.respond(400)
        try:
            output = json.dumps(check(text)).encode()
        except Exception:
            return self.respond(503)
        self.respond(200, output)


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        server.host = "127.0.0.1:" + str(server.server_port)
        url = "http://" + server.host + "/"
        print(url, flush=True)
        if "--test" not in sys.argv:
            print("智賦香江已啟動。使用期間請保留此視窗，按 Ctrl+C 停止。")
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
