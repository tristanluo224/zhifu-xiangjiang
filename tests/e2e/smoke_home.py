"""E2E-03: exercise the offline demo with no service credentials or live TTS."""
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from ui.mock_data import DEMO_SCENARIOS
from voice.tts import TTSUnavailable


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
        html = "\n".join(item.value for item in self.app.markdown)
        self.assertIn("演示模式", html)
        return html

    def test_four_examples(self):
        for key, heading in [("high", "高度可疑"), ("check", "需要核實"),
                             ("normal", "暫未發現明顯風險"), ("unknown", "暫時無法判斷")]:
            with self.subTest(key=key):
                self.app.selectbox[0].set_value(key).run()
                self.assertNotIn("證據與來源", self.page())
                self.app.button[0].click().run()
                html = self.page()
                for label in (heading, "演示資料", "證據與來源", "你可以咁做", "需要留意"):
                    self.assertIn(label, html)
                self.assertEqual("模擬守護人提示" in html, key == "high")
                self.assertGreaterEqual(html.count("未執行"), 3)
                self.assertNotIn("已完成", html)
        self.tts.assert_not_called()

    def test_edit_clears_result_and_rejects_non_examples(self):
        self.app.button[0].click().run()
        self.assertIn("模擬守護人提示", self.page())
        for count, notice in [(2000, "只支援固定示例"), (2001, "訊息太長"), (0, "請先貼上訊息")]:
            self.app.text_area[0].set_value("甲" * count).run()
            self.assertNotIn("模擬守護人提示", self.page())
            self.app.button[0].click().run()
            self.assertNotIn("證據與來源", self.page())
            self.assertTrue(any(notice in i.value for i in [*self.app.info, *self.app.warning]))
            self.assertEqual(len(self.app.button), 1)
        self.tts.assert_not_called()

    def test_voice_failure_preserves_text(self):
        self.app.button[0].click().run()
        self.tts.assert_not_called()
        self.app.button(key="c_play_voice").click().run()
        short = DEMO_SCENARIOS["high"].result["voice_text"]
        self.assertNotIn(self.app.text_area[0].value, short)
        self.assertLessEqual(len(short), 300)
        self.tts.assert_called_once_with(short)
        self.assertTrue(any("暫時未能播放" in item.value for item in self.app.warning))
        self.assertIn(short, self.page())


if __name__ == "__main__":
    unittest.main(verbosity=2)
