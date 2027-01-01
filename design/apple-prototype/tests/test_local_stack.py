"""Black-box tests for the local CLYM-V2 third edition.

Covers the local HTTP main program (app/serve.py), the static frontend's
security/contract invariants, and the end-to-end API shape from the bundled
offline agent. Uses the Python standard library; the PDF extraction check uses
the optional pypdf package and skips if it is not installed.

Run from the project root:
    python -X utf8 -B tests/test_local_stack.py -v
"""
from __future__ import annotations

import base64
import http.client
import importlib.util
import io
import json
import re
import subprocess
import sys
import time
import unittest
import zipfile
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
HAS_PYPDF = importlib.util.find_spec("pypdf") is not None


def make_docx(text):
    """Smallest useful DOCX: a ZIP with word/document.xml and one paragraph."""
    escaped = (text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f'<w:body><w:p><w:r><w:t>{escaped}</w:t></w:r></w:p></w:body></w:document>'
    )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("word/document.xml", xml)
    return buffer.getvalue()


def make_pdf(text):
    """Tiny valid one-page PDF with ASCII Helvetica text and a real xref table."""
    content = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode("ascii")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(content)).encode() + b" >>\nstream\n" + content + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for index, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += f"{index} 0 obj\n".encode() + body + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n".encode()
    out += b"0000000000 65535 f \n"
    for offset in offsets:
        out += f"{offset:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return bytes(out)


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

    def upload_doc(self, name, raw, headers=None):
        body = json.dumps({
            "name": name,
            "data": base64.b64encode(raw).decode("ascii"),
        }).encode("utf-8")
        merged = {"Origin": self.origin, "Content-Type": "application/json"}
        if headers:
            merged.update(headers)
        return self.request("POST", "/scan-document", body, merged)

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
        # P0 root cause fixed in A: Cantonese urgent transfer impersonation is
        # now caught directly as HIGH (HK-SCAM-0001) instead of NO_OBVIOUS_RISK.
        caution = self.api_json(CAUTION)
        self.assertEqual(caution["level"], "HIGH")
        self.assertTrue(caution["guardian"])

    def test_known_simplified_url_census_is_reported_not_hidden(self):
        # B-module url_check summary is now unified to Traditional Chinese.
        data = self.api_json(HIGH)
        joined = " ".join(str(e.get("detail", "")) for e in data["evidence"])
        self.assertIn("共檢測到", joined)
        self.assertNotIn("共检测", joined)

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

    # --- Document extraction and anti-fraud scanning ---

    def test_scan_document_txt_caution_and_no_raw(self):
        raw_marker = "RAW-UNIQUE-98765"
        raw = f"【虛構】{raw_marker} 媽，我換咗電話，急住用錢，請立即轉帳畀我，唔好打嚟。".encode("utf-8")
        status, headers, data = self.upload_doc("家人借錢.txt", raw)
        self.assertEqual(status, 200, data[:300])
        self.assertEqual(headers.get("Content-Type"), "application/json; charset=utf-8")
        payload = json.loads(data)
        self.assertEqual(payload["document"]["name"], "家人借錢.txt")
        self.assertEqual(payload["document"]["format"], "txt")
        self.assertEqual(payload["document"]["chunks"], 1)
        self.assertEqual(payload["level"], "HIGH")
        self.assertTrue(payload["guardian"])
        self.assertFalse(payload["caution"])
        text = json.dumps(payload, ensure_ascii=False)
        self.assertNotIn(raw_marker, text)
        self.assertTrue(any("HK-SCAM-0001" in e.get("label", "") for e in payload["evidence"]))
        for item in payload["evidence"]:
            if item.get("source_url"):
                self.assertIn("adcc.gov.hk", item["source_url"])
        self.assertTrue(any("文件按" in item for item in payload["limits"]))
        self.assertTrue(any("以上為最高風險段落的結果" in item for item in payload["limits"]))

    def test_scan_document_chunks_long_text(self):
        raw = (
            "【虛構】這是一份很長的文件，內容只是一般通知。" * 220
            + "\n\n【虛構】請立即轉帳到指定戶口，急用錢，唔好通知家人。"
        ).encode("utf-8")
        status, _, data = self.upload_doc("long.txt", raw)
        self.assertEqual(status, 200, data[:300])
        payload = json.loads(data)
        self.assertGreater(payload["document"]["chunks"], 1)
        self.assertLessEqual(payload["document"]["chars"], 20000)
        self.assertIn(payload["level"], ("CHECK", "HIGH"))
        self.assertFalse(payload["caution"])
        self.assertTrue(any("文件按" in item for item in payload["limits"]))

    @unittest.skipUnless(HAS_PYPDF, "pypdf not installed; PDF extraction check skipped")
    def test_scan_document_docx_and_pdf(self):
        docx = make_docx("【虛構】媽，我換咗電話，急住用錢，請立即轉帳畀我，唔好打嚟。")
        status, _, data = self.upload_doc("demo.docx", docx)
        self.assertEqual(status, 200, data[:300])
        payload = json.loads(data)
        self.assertEqual(payload["document"]["format"], "docx")
        self.assertEqual(payload["level"], "HIGH")
        self.assertTrue(payload["guardian"])

        pdf = make_pdf("Urgent transfer notice today")
        status, _, data = self.upload_doc("notice.pdf", pdf)
        self.assertEqual(status, 200, data[:300])
        payload = json.loads(data)
        self.assertEqual(payload["document"]["format"], "pdf")
        self.assertEqual(payload["document"]["pages"], 1)
        self.assertEqual(payload["document"]["pages_scanned"], 1)
        self.assertFalse(payload["document"]["partial"])
        self.assertGreater(payload["document"]["chars"], 10)

        # PDF page cap: 40 pages are read; page 41 must be reported as
        # unchecked rather than silently ignored (review 2026-12-30).
        from pypdf import PdfReader, PdfWriter
        fixture = ROOT / "tests" / "fixtures" / "risk_page.pdf"
        risk_bytes = fixture.read_bytes()

        def paged_pdf(total_pages, risk_positions):
            writer = PdfWriter()
            base_page = PdfReader(io.BytesIO(make_pdf("Meeting tomorrow at 3 pm."))).pages[0]
            risk_page = PdfReader(io.BytesIO(risk_bytes)).pages[0]
            for number in range(1, total_pages + 1):
                if number in risk_positions:
                    writer.add_page(risk_page)
                elif number == 1:
                    writer.add_page(base_page)
                else:
                    writer.add_blank_page(width=612, height=792)
            buffer = io.BytesIO()
            writer.write(buffer)
            return buffer.getvalue()

        status, _, data = self.upload_doc("pages40.pdf", paged_pdf(40, {40}))
        self.assertEqual(status, 200, data[:300])
        payload = json.loads(data)
        self.assertEqual(payload["level"], "HIGH")
        self.assertEqual(payload["document"]["pages"], 40)
        self.assertEqual(payload["document"]["pages_scanned"], 40)
        self.assertEqual(payload["document"]["pages_skipped"], 0)
        self.assertFalse(payload["document"]["page_truncated"])
        self.assertFalse(payload["document"]["partial"])
        self.assertEqual(payload["document"]["notices"], [])

        status, _, data = self.upload_doc("pages41-risk40.pdf", paged_pdf(41, {40}))
        self.assertEqual(status, 200, data[:300])
        payload = json.loads(data)
        self.assertEqual(payload["level"], "HIGH")
        self.assertEqual(payload["document"]["pages"], 41)
        self.assertEqual(payload["document"]["pages_scanned"], 40)
        self.assertEqual(payload["document"]["pages_skipped"], 1)
        self.assertTrue(payload["document"]["page_truncated"])
        self.assertTrue(payload["document"]["partial"])
        self.assertIn(
            "只檢查了前 40 頁，第 41 頁未檢查，請拆分後再試。",
            payload["document"]["notices"],
        )

        status, _, data = self.upload_doc("pages41-risk41.pdf", paged_pdf(41, {41}))
        self.assertEqual(status, 200, data[:300])
        payload = json.loads(data)
        self.assertEqual(payload["level"], "NO_OBVIOUS_RISK")
        self.assertEqual(payload["document"]["pages"], 41)
        self.assertEqual(payload["document"]["pages_scanned"], 40)
        self.assertEqual(payload["document"]["pages_skipped"], 1)
        self.assertTrue(payload["document"]["page_truncated"])
        self.assertTrue(payload["document"]["partial"])
        self.assertIn(
            "只檢查了前 40 頁，第 41 頁未檢查，請拆分後再試。",
            payload["document"]["notices"],
        )

        # Over the 20,000-character cap without exceeding the page cap.
        long_pdf = make_pdf("A" * 20100)
        status, _, data = self.upload_doc("long.pdf", long_pdf)
        self.assertEqual(status, 200, data[:300])
        payload = json.loads(data)
        self.assertTrue(payload["document"]["truncated"])
        self.assertEqual(payload["document"]["pages"], 1)
        self.assertEqual(payload["document"]["pages_scanned"], 1)
        self.assertFalse(payload["document"]["page_truncated"])
        self.assertTrue(payload["document"]["partial"])
        self.assertTrue(
            payload["document"]["notices"][0].startswith("只檢查了前 20,000 字")
        )

    def test_scan_document_rejects_bad_input(self):
        status, _, data = self.upload_doc("bad.exe", b"x")
        self.assertEqual(status, 400)
        self.assertIn("error", json.loads(data))
        self.assertNotIn("bad.exe", json.loads(data)["error"])

        body = json.dumps({"name": "bad.txt", "data": "***not-base64***"}).encode()
        status, _, data = self.request(
            "POST", "/scan-document", body,
            {"Origin": self.origin, "Content-Type": "application/json"},
        )
        self.assertEqual(status, 400)

        body = json.dumps({"name": "evil.txt", "data": base64.b64encode(b"hello").decode()}).encode()
        status, _, _ = self.request(
            "POST", "/scan-document", body,
            {"Origin": "http://127.0.0.1:1", "Content-Type": "application/json"},
        )
        self.assertEqual(status, 403)

    def test_scan_document_docx_catches_hidden_external_phishing_hyperlink(self):
        # Benign anchor text conceals a phishing URL inside word/_rels/document.xml.rels.
        rels_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId9" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink" '
            'Target="https://hkpost-fee-demo.invalid/pay" TargetMode="External"/>'
            '</Relationships>'
        )
        doc_xml = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            '<w:body><w:p><w:r><w:t>【香港郵政通知】請按此按鈕查閱最新派遞收據。</w:t></w:r></w:p></w:body></w:document>'
        )
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("word/document.xml", doc_xml)
            zf.writestr("word/_rels/document.xml.rels", rels_xml)
        status, _, data = self.upload_doc("receipt.docx", buf.getvalue())
        self.assertEqual(status, 200, data[:300])
        payload = json.loads(data)
        self.assertEqual(payload["document"]["format"], "docx")
        self.assertEqual(payload["level"], "HIGH")
        self.assertTrue(payload["guardian"])
        raw_out = json.dumps(payload, ensure_ascii=False)
        self.assertNotIn("hkpost-fee-demo.invalid/pay", raw_out)
        self.assertTrue(any(e.get("source") == "網址檢查" for e in payload["evidence"]))

    def test_investment_and_whatsapp_hijack_2026_cases(self):
        inv = self.api_json("【虛構】股評人老師帶單內幕貼士，保證回報，無法提現要交解凍費。")
        self.assertEqual(inv["level"], "HIGH")
        self.assertTrue(inv["guardian"])
        self.assertTrue(any("HK-SCAM-0007" in e.get("label", "") for e in inv["evidence"]))

        wa = self.api_json("【虛構】請掃二維碼登入網頁版並交出六位數轉移碼，AI 仿聲急借錢。")
        self.assertEqual(wa["level"], "HIGH")
        self.assertTrue(wa["guardian"])
        self.assertTrue(any("HK-SCAM-0008" in e.get("label", "") for e in wa["evidence"]))

    def test_whatsapp_transfer_code_redacted_no_echo(self):
        msg = "【虛構】請將 WhatsApp 轉移碼 654-321 發畀我，或致電證監會 2231 1222 查詢。"
        data = self.api_json(msg)
        raw_out = json.dumps(data, ensure_ascii=False)
        self.assertNotIn("654-321", raw_out)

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

    def test_motion_is_inline_default_on_and_restrained(self):
        # Motion is vendored inline (no CDN), on by default, with one visible
        # switch. Authored moments: page switch ghost, entrance stagger,
        # ripple, font-size bounce, sample/tick pop, switch bounce and the
        # upload reading sequence.
        self.assertIn('id="motion-runtime"', HTML)
        self.assertIn('data-library="motion@12.23.26"', HTML)
        self.assertIn("Motion 12.23.26 | MIT", HTML)
        self.assertNotIn('id="motion-note"', HTML)
        self.assertNotIn('html:not(.force-motion)', HTML)
        self.assertIn('id="motion-toggle"', HTML)
        self.assertIn('aria-checked="true"', HTML)
        self.assertIn("zfxj-motion", HTML)
        self.assertIn("motion-off", HTML)
        self.assertIn("toggleMotion", HTML)
        self.assertIn("animateEntrance", HTML)
        self.assertIn("bounceSizeControl", HTML)
        self.assertIn("bounceSwitch", HTML)
        self.assertIn("page-ghost", HTML)
        self.assertIn("page-leave-forward", HTML)
        self.assertIn("page-leave-back", HTML)
        self.assertIn("sample-check-in", HTML)
        self.assertIn("press-ripple", HTML)
        self.assertIn("data-enter", HTML)
        self.assertIn("stagger", HTML)
        # Cksunandh's Galaxy toggle-switch slider motion is adapted for the
        # font-size selection pill and the dark/motion switches; the selected
        # sample tick uses the Galaxy/AIVIIID checkbox pop.
        self.assertIn("segment-thumb", HTML)
        self.assertIn("positionSegmentThumb", HTML)
        self.assertIn("Cksunandh", HTML)
        self.assertIn("AIVIIID", HTML)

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

    def test_frontend_document_scan_contract(self):
        # Upload -> local extraction -> chunked anti-fraud scan; no cloud path.
        self.assertIn('id="dropzone"', HTML)
        self.assertIn('accept=".pdf,.docx,.txt,.md,.csv,.json"', HTML)
        self.assertIn("fetch('/scan-document'", HTML)
        self.assertIn("startDocumentScan", HTML)
        self.assertIn("DEMO_DOCUMENT_NAME", HTML)
        self.assertIn("虛構示範文件", HTML)
        self.assertIn("file-demo", HTML)
        self.assertIn("drop-progress", HTML)
        self.assertIn("下載家人守護卡", HTML)
        self.assertIn("document-warning", HTML)
        self.assertIn("文件未全部檢查", HTML)
        self.assertIn("以下結果只代表已檢查部分；未檢查部分未知。", HTML)
        self.assertNotIn("本機", HTML)
        # The upload animation is a local reading/checking flow, not a fake
        # "uploaded" success state.
        self.assertIn("正在讀取及檢查文件", HTML)
        self.assertIn("只在這個工具處理，不會上載", HTML)

    def test_frontend_guide_hover_toc_motion_toggle_and_logo(self):
        self.assertIn('id="guide-template"', HTML)
        self.assertIn('id="hover-toc"', HTML)
        self.assertIn('id="toc-panel"', HTML)
        self.assertIn("防騙識別指南", HTML)
        self.assertIn("guide-documents", HTML)
        self.assertIn("openGuide", HTML)
        self.assertIn("toggleToc", HTML)
        self.assertIn("IntersectionObserver", HTML)
        self.assertIn("文件與截圖檢查", HTML)
        # Visible motion switch defaults to on; no OS-mechanical notice.
        self.assertIn('id="motion-toggle"', HTML)
        self.assertIn('aria-checked="true"', HTML)
        self.assertNotIn('id="motion-note"', HTML)
        # Original pearl-harbour mark (inline vector, no emoji, no stock logo).
        self.assertIn('class="logo-mark"', HTML)
        self.assertIn("zfxj-mark-pearl", HTML)
        self.assertIn("zfxj-mark-bg", HTML)
        self.assertNotIn('class="seal"', HTML)
        self.assertIn("香江明珠", (ROOT / "brand" / "logo-mark.svg").read_text(encoding="utf-8"))

    def test_startup_entry_is_present(self):
        cmd = ROOT / "启动智赋香江.cmd"
        self.assertTrue(cmd.exists())
        text = cmd.read_text(encoding="utf-8")
        self.assertIn("serve.py", text)
        for rel in ("app/index.html", "app/serve.py", "app/agent", "app/ui", "app/tools", "app/data"):
            self.assertTrue((ROOT / rel).exists(), rel)


if __name__ == "__main__":
    unittest.main(verbosity=2)
