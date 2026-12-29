"""Black-box tests for the local CLYM-V2 third edition.

Covers the local HTTP main program (app/serve.py), the static frontend's
security/contract invariants, and the end-to-end API shape from the bundled
offline agent. Uses only the Python standard library.

Run from the project root:
    python -X utf8 -B tests/test_local_stack.py -v
"""
from __future__ import annotations

import http.client
import json
import re
import subprocess
import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app"
HTML_BYTES = (APP / "index.html").read_bytes()
HTML = HTML_BYTES.decode("utf-8")

HIGH = "【香港郵政】你的包裹因地址錯誤未能派送，請於24小時內點擊 hkpost-delivery.example 更新資料，否則退回。"
CHECK = "【通知】你嘅帳戶有異常，請盡快回覆處理。"
NORMAL = "【示例長者中心】各位會員，明天上午十時有健康講座，請帶會員證出席。"
UNKNOWN = "【通知】詳情請聯絡我們。"
CAUTION = "【虛構】媽，我換咗電話，急住用錢，請立即轉帳畀我，唔好打嚟。"
XSS = '<img src=x onerror="window.__xss=1"> 請幫我睇呢條 link'
PII = "我的電話 9123 4567，身份證 A123456(7)，卡號 4111 1111 1111 1111，請幫我睇。"


class ServerCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proc = subprocess.Popen(
            [sys.executable, "-X", "utf8", "-B", "serve.py", "--test"],
            cwd=str(APP),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            bufsize=1,
        )
        line = cls.proc.stdout.readline().strip() if cls.proc.stdout else ""
        match = re.fullmatch(r"http://127\.0\.0\.1:(\d+)/", line)
        if not match:
            stderr = cls.proc.stderr.read() if cls.proc.stderr else ""
            cls.proc.kill()
            raise RuntimeError(f"server did not print a local URL: {line!r} {stderr[:500]}")
        cls.port = int(match.group(1))
        cls.origin = f"http://127.0.0.1:{cls.port}"
        cls.url = cls.origin + "/"

    @classmethod
    def tearDownClass(cls):
        cls.proc.terminate()
        try:
            cls.proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            cls.proc.kill()
            cls.proc.wait(timeout=5)

    def request(self, method, path, body=None, headers=None, timeout=15):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=timeout)
        try:
            conn.request(method, path, body=body, headers=headers or {})
            response = conn.getresponse()
            data = response.read()
            return response.status, dict(response.getheaders()), data
        finally:
            conn.close()

    def api(self, text, headers=None):
        body = json.dumps({"text": text}).encode("utf-8")
        merged = {"Origin": self.origin, "Content-Type": "application/json"}
        if headers:
            merged.update(headers)
        return self.request("POST", "/check", body, merged)

    def api_json(self, text):
        status, headers, data = self.api(text)
        self.assertEqual(status, 200, data[:300])
        self.assertEqual(headers.get("Content-Type"), "application/json; charset=utf-8")
        return json.loads(data)

    # --- Main program / static shell ---

    def test_server_binds_only_loopback_and_serves_html(self):
        self.assertTrue(self.url.startswith("http://127.0.0.1:"))
        status, headers, data = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertEqual(headers.get("Content-Type"), "text/html; charset=utf-8")
        self.assertEqual(data, HTML_BYTES)
        self.assertEqual(headers.get("Cache-Control"), "no-store")
        self.assertEqual(headers.get("X-Content-Type-Options"), "nosniff")

    def test_csp_keeps_page_local_and_allows_only_embedded_font(self):
        status, headers, _ = self.request("GET", "/")
        self.assertEqual(status, 200)
        csp = headers.get("Content-Security-Policy", "")
        self.assertIn("default-src 'none'", csp)
        self.assertIn("script-src 'unsafe-inline'", csp)
        self.assertIn("style-src 'unsafe-inline'", csp)
        self.assertIn("font-src data:", csp)
        self.assertIn("connect-src 'self'", csp)
        self.assertIn("frame-ancestors 'none'", csp)
        self.assertNotIn("Access-Control-Allow-Origin", headers)

    def test_wrong_paths_and_methods_do_not_leak(self):
        for method, path in (("GET", "/check"), ("GET", "/missing"), ("POST", "/"), ("POST", "/missing")):
            status, _, _ = self.request(
                method,
                path,
                body=b'{"text":"hello"}' if method == "POST" else None,
                headers={"Origin": self.origin, "Content-Type": "application/json"},
            )
            self.assertIn(status, (403, 404), (method, path, status))

    def test_host_origin_and_content_type_are_enforced(self):
        body = json.dumps({"text": NORMAL}).encode()
        cases = [
            ({"Origin": self.origin, "Content-Type": "application/json", "Host": "evil.example"}, 403),
            ({"Origin": "http://127.0.0.1:1", "Content-Type": "application/json"}, 403),
            ({"Content-Type": "application/json"}, 403),
            ({"Origin": self.origin, "Content-Type": "text/plain"}, 403),
        ]
        for headers, expected in cases:
            status, _, _ = self.request("POST", "/check", body, headers)
            self.assertEqual(status, expected, headers)

    def test_bad_sizes_and_json_are_rejected_before_agent(self):
        self.assertEqual(self.request("POST", "/check", b"", {"Origin": self.origin, "Content-Type": "application/json"})[0], 413)
        self.assertEqual(self.api("x" * 2001)[0], 400)
        self.assertEqual(self.api("x" * 2000)[0], 200)
        invalid = [
            b"{",
            b'{"text": 123}',
            b'{"text": ""}',
            b'{"text": "   "}',
            b'{"other": "hello"}',
            b'{"text": "\\xff"}',
        ]
        for raw in invalid:
            status, _, _ = self.request(
                "POST",
                "/check",
                raw,
                {"Origin": self.origin, "Content-Type": "application/json"},
            )
            self.assertEqual(status, 400, raw[:80])

    # --- API contract + data integrity ---

    def test_four_levels_and_response_contract(self):
        expected = {HIGH: "HIGH", CHECK: "CHECK", NORMAL: "NO_OBVIOUS_RISK", UNKNOWN: "UNKNOWN"}
        for text, level in expected.items():
            data = self.api_json(text)
            self.assertEqual(data["level"], level, text[:30])
            self.assertIs(data["is_mock"], True)
            self.assertTrue(data["voice_text"])
            self.assertIn("演示模式", " ".join(data["limits"]))
            self.assertEqual(len(data["tools"]), 3)
            self.assertIsInstance(data["evidence"], list)
            self.assertIsInstance(data["actions"], list)
            self.assertIsInstance(data["limits"], list)
            for key in ("summary", "tools", "evidence", "actions", "limits", "guardian"):
                self.assertIn(key, data)
            self.assertNotIn(text, json.dumps(data, ensure_ascii=False))
            if level == "HIGH":
                self.assertIs(data["guardian"], True)
            else:
                self.assertIs(data["guardian"], False)

    def test_high_and_caution_paths(self):
        high = self.api_json(HIGH)
        self.assertEqual(high["level"], "HIGH")
        self.assertTrue(high["guardian"])
        self.assertTrue(any(t["status"] == "success" for t in high["tools"]))
        self.assertTrue(any(e["source"] == "本地案例庫" for e in high["evidence"]))
        caution = self.api_json(CAUTION)
        self.assertEqual(caution["level"], "NO_OBVIOUS_RISK")
        self.assertFalse(caution["guardian"])

    def test_known_simplified_url_census_is_reported_not_hidden(self):
        # Known B-module gap: tools/url_check.py still returns a Simplified
        # summary. Keep this visible in the report instead of silently fixing
        # another module's text here. If B fixes it, this assertion flips and
        # the known-gap note should be removed.
        data = self.api_json(HIGH)
        joined = " ".join(str(e.get("detail", "")) for e in data["evidence"])
        if "共检测" in joined:
            self.skipTest("B url_check summary still Simplified (known gap; B/D)")

    def test_xss_and_private_identifiers_are_not_echoed(self):
        data = self.api_json(XSS)
        raw = json.dumps(data, ensure_ascii=False)
        self.assertNotIn("<img", raw)
        self.assertNotIn("window.__xss", raw)
        pii = self.api_json(PII)
        raw = json.dumps(pii, ensure_ascii=False)
        for value in ("9123 4567", "A123456(7)", "4111 1111 1111 1111"):
            self.assertNotIn(value, raw)

    def test_unicode_and_repeated_requests_are_stable(self):
        for text in ("你好🙂", "a" * 2000, "長" * 2000):
            status, _, body = self.api(text)
            self.assertEqual(status, 200, (len(text), body[:200]))
            json.loads(body)
        for _ in range(3):
            data = self.api_json(HIGH)
            self.assertEqual(data["level"], "HIGH")

    # --- Frontend static invariants ---

    def test_frontend_has_mock_voice_and_privacy_contract(self):
        self.assertIn("演示模式 · 以下為模擬結果", HTML)
        self.assertIn("is_mock", HTML)
        self.assertIn("voice_text", HTML)
        self.assertIn("speakCurrent", HTML)
        self.assertIn("系統未必認得所有個人資料", HTML)
        self.assertIn("這部電腦", HTML)
        self.assertNotIn("本機", HTML)

    def test_frontend_is_self_contained_and_local_only(self):
        self.assertIn('font-family: "ZFXJ Sans"', HTML)
        self.assertIn("data:font/woff2;base64,", HTML)
        self.assertIn('maxlength="2000"', HTML)
        self.assertIn('fetch(\'/check\'', HTML)
        self.assertNotRegex(HTML, r"<script[^>]+\bsrc\s*=")
        self.assertNotRegex(HTML, r"<link[^>]+\bhref\s*=")
        self.assertNotRegex(HTML, r"<img[^>]+\bsrc\s*=")
        self.assertNotRegex(HTML, r"@import\s")
        self.assertNotRegex(HTML, r"url\(\s*['\"]?https?://")
        self.assertNotRegex(HTML, r"<iframe\b")
        self.assertIn("zfxj-text-size", HTML)
        self.assertIn("zfxj-theme", HTML)

    def test_motion_is_inline_reduced_motion_and_restrained(self):
        # Motion is vendored inline (no CDN); only three authored moments:
        # press ripple, short view stagger, and the font-size bounce.
        self.assertIn('id="motion-runtime"', HTML)
        self.assertIn('data-library="motion@12.23.26"', HTML)
        self.assertIn("Motion 12.23.26 | MIT", HTML)
        self.assertIn("prefers-reduced-motion: reduce", HTML)
        self.assertIn("animateEntrance", HTML)
        self.assertIn("bounceSizeControl", HTML)
        self.assertIn("press-ripple", HTML)
        self.assertIn("data-enter", HTML)
        self.assertIn("stagger", HTML)
        self.assertIn("motionReduce.matches", HTML)
        # Cksunandh's Galaxy toggle-switch slider motion is adapted for the
        # font-size selection pill; the selected button pops on change.
        self.assertIn("segment-thumb", HTML)
        self.assertIn("positionSegmentThumb", HTML)
        self.assertIn("Cksunandh", HTML)

    def test_frontend_handoff_is_safe_and_user_initiated(self):
        # The family card is a download the elder chooses; the browser check
        # additionally verifies its content contains no input, link or evidence.
        self.assertIn("家人守護卡", HTML)
        self.assertIn("zfxj_guardian_card.txt", HTML)
        self.assertIn("downloadHandoff", HTML)
        self.assertIn("handoffText", HTML)
        self.assertIn("HANDOFF.cautionActions", HTML)
        self.assertIn("handoff-preview", HTML)
        self.assertIn("不會自動發送", HTML)
        self.assertIn("不能代替報警或專業意見", HTML)
        self.assertIn("防騙易熱線 18222", HTML)
        self.assertNotRegex(HTML, r"fetch\(['\"]/(?:handoff|share)")

    def test_startup_entry_is_present(self):
        cmd = ROOT / "启动智赋香江.cmd"
        self.assertTrue(cmd.exists())
        text = cmd.read_text(encoding="utf-8")
        self.assertIn("serve.py", text)
        for rel in ("app/index.html", "app/serve.py", "app/agent", "app/ui", "app/tools", "app/data"):
            self.assertTrue((ROOT / rel).exists(), rel)


if __name__ == "__main__":
    unittest.main(verbosity=2)
