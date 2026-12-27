"""E2E-03: exercise the offline home flow through A's mock backend.

No service credentials, real personal data or live TTS is used. The page must
show whatever A's analyze_message() returns, including honest tool statuses.
"""
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from agent import analyze_message
from ui import formats
from ui.mock_data import DEMO_SCENARIOS
from voice.tts import TTSUnavailable

CUSTOM_TEXT = "這是一段不是示範樣本的訊息，請幫我看看。"


class MockHome(unittest.TestCase):
    def setUp(self):
        if (ROOT / ".env").exists() or (ROOT / ".streamlit/secrets.toml").exists():
            self.fail("Use a clean checkout without local secrets.")
        self.enterContext(patch.dict(os.environ, MODEL_PROVIDER="mock", MODEL_API_KEY="",
                                     MODEL_BASE_URL="", MODEL_NAME=""))
        self.tts = self.enterContext(patch("ui.render.synthesize_cantonese",
                                           side_effect=TTSUnavailable("offline test")))
        self.app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=15).run()
        self.assertIn("智賦香江", self.app.title[0].value)
        self.assertIn("請先刪走姓名", self.page())

    def page(self):
        self.assertFalse(self.app.exception)
        return "\n".join(item.value for item in self.app.markdown)

    def _expected(self, text):
        return analyze_message(text).to_dict()

    def _assert_result(self, html, expected):
        self.assertIn(formats.risk_copy(expected["risk_level"]), html)
        self.assertIn(expected["summary"], html)
        self.assertIn("證據與來源", html)
        self.assertIn("你可以咁做", html)
        self.assertIn("需要留意", html)
        if formats.is_mock_result(expected):
            self.assertIn("演示模式", html)
        for row in formats.tool_rows(expected):
            self.assertIn(row["status_label"], html)
            if row["note"]:
                self.assertIn(row["note"], html)
        for item in formats.evidence_items(expected):
            self.assertIn(item["source"], html)
            self.assertIn(item["label"], html)
        self.assertEqual(
            "模擬守護人提示" in html,
            formats.guardian_should_show(expected),
        )

    def test_four_examples_use_backend(self):
        for key in ("high", "check", "normal", "unknown"):
            with self.subTest(key=key):
                self.app.selectbox[0].set_value(key).run()
                self.assertNotIn("證據與來源", self.page())
                expected = self._expected(DEMO_SCENARIOS[key].input_text)
                self.app.button[0].click().run()
                self._assert_result(self.page(), expected)
        self.tts.assert_not_called()

    def test_high_example_shows_real_offline_tool_evidence(self):
        expected = self._expected(DEMO_SCENARIOS["high"].input_text)
        self.assertEqual(set(expected["tool_status"].values()), {"success"})
        self.assertTrue({
            "scam_db", "url_check", "official_source"
        } <= {item["source_type"] for item in expected["evidence"]})
        self.app.button[0].click().run()
        html = self.page()
        for label in ("本地案例庫", "網址檢查", "官方來源", "已完成", "HK-SCAM-0002"):
            self.assertIn(label, html)
        self.assertNotIn("未執行", html)

    def test_custom_input_is_analysed_and_edit_hides_stale_result(self):
        self.assertNotIn("證據與來源", self.page())
        expected = self._expected(CUSTOM_TEXT)
        self.app.text_area[0].set_value(CUSTOM_TEXT).run()
        self.app.button[0].click().run()
        html = self.page()
        self._assert_result(html, expected)
        self.assertNotIn("只支援固定示例", html)
        self.app.text_area[0].set_value("另一段文字").run()
        self.assertNotIn("證據與來源", self.page())
        self.assertEqual(len(self.app.button), 1)
        self.tts.assert_not_called()

    def test_empty_and_too_long_inputs(self):
        for count, notice in [(0, "請先貼上訊息"), (2001, "訊息太長")]:
            with self.subTest(count=count):
                self.app.text_area[0].set_value("甲" * count).run()
                self.assertNotIn("證據與來源", self.page())
                self.app.button[0].click().run()
                self.assertNotIn("證據與來源", self.page())
                self.assertTrue(any(notice in item.value for item in self.app.warning))
        self.tts.assert_not_called()

    def test_voice_failure_preserves_text(self):
        expected = self._expected(DEMO_SCENARIOS["high"].input_text)
        self.app.button[0].click().run()
        self.tts.assert_not_called()
        self.app.button(key="c_play_voice").click().run()
        short = expected["voice_text"]
        self.assertNotIn(self.app.text_area[0].value, short)
        self.assertLessEqual(len(short), 300)
        self.tts.assert_called_once_with(short)
        self.assertTrue(any("暫時未能播放" in item.value for item in self.app.warning))
        self.assertIn(short, self.page())


if __name__ == "__main__":
    unittest.main(verbosity=2)
