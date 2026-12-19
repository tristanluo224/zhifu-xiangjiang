"""C module tests: input validation, honest mock fixtures and Mock UI flow.

Run from the repository root:
    python -B tests/test_ui.py -v
No API key, model, network or real personal data is used.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from streamlit.testing.v1 import AppTest  # noqa: E402

from ui import formats  # noqa: E402
from ui.mock_data import DEMO_SCENARIOS  # noqa: E402
from ui.texts import (  # noqa: E402
    EMPTY_INPUT_MESSAGE,
    MAX_INPUT_CHARS,
    TOO_LONG_MESSAGE,
    TOOL_NOT_RUN,
    TOOL_DONE,
)
from voice.tts import TTSUnavailable, synthesize_cantonese  # noqa: E402

APP = ROOT / "app.py"
HIGH_TEXT = DEMO_SCENARIOS["high"].input_text


def all_markdown(at: AppTest) -> str:
    return "\n".join(item.value for item in at.markdown)


class HelperTests(unittest.TestCase):
    def test_validate_input(self):
        self.assertEqual(formats.validate_input(""), EMPTY_INPUT_MESSAGE)
        self.assertEqual(formats.validate_input("   \n"), EMPTY_INPUT_MESSAGE)
        self.assertIsNone(formats.validate_input("短訊"))
        self.assertEqual(
            formats.validate_input("x" * (MAX_INPUT_CHARS + 1)), TOO_LONG_MESSAGE
        )
        self.assertIsNone(formats.validate_input("x" * MAX_INPUT_CHARS))

    def test_mock_fixtures_cover_all_levels_and_honest_states(self):
        self.assertEqual(
            {s.result["risk_level"] for s in DEMO_SCENARIOS.values()},
            {"HIGH", "CHECK", "NO_OBVIOUS_RISK", "UNKNOWN"},
        )
        for scenario in DEMO_SCENARIOS.values():
            result = scenario.result
            self.assertTrue(result["is_mock"])
            self.assertEqual(
                set(result["tool_status"].values()), {"not_run"}
            )
            self.assertTrue(result["limitations"])
            self.assertTrue(result["evidence"])
            self.assertTrue(all(e["source_type"] == "mock" for e in result["evidence"]))
            self.assertEqual(
                result["guardian_alert"], result["risk_level"] == "HIGH"
            )

    def test_guardian_only_for_high_with_flag(self):
        self.assertTrue(formats.guardian_should_show({"risk_level": "HIGH", "guardian_alert": True}))
        self.assertFalse(formats.guardian_should_show({"risk_level": "HIGH", "guardian_alert": False}))
        self.assertFalse(formats.guardian_should_show({"risk_level": "UNKNOWN", "guardian_alert": True}))

    def test_tool_rows_show_not_run_and_no_match_message(self):
        rows = formats.tool_rows(DEMO_SCENARIOS["high"].result)
        self.assertEqual({row["status_label"] for row in rows}, {TOOL_NOT_RUN})
        self.assertFalse(any(row["status_label"] == TOOL_DONE for row in rows))
        risky = {
            "risk_level": "CHECK",
            "guardian_alert": False,
            "tool_status": {
                "url_check": "success",
                "search_scam_db": "success",
                "lookup_official": "failed",
            },
            "evidence": [],
        }
        rows = formats.tool_rows(risky)
        by_key = {row["key"]: row for row in rows}
        self.assertEqual(by_key["url_check"]["status_label"], TOOL_DONE)
        self.assertEqual(by_key["url_check"]["note"], "本地清單未匹配")
        self.assertEqual(by_key["search_scam_db"]["note"], "本地資料未有相符記錄")
        self.assertEqual(by_key["lookup_official"]["status_label"], "今次未能完成檢查")

    def test_tts_input_guards_do_not_need_network(self):
        with self.assertRaises(ValueError):
            synthesize_cantonese("")
        with self.assertRaises(ValueError):
            synthesize_cantonese("x" * 301)


class AppTests(unittest.TestCase):
    def test_initial_page_and_empty_input(self):
        at = AppTest.from_file(str(APP)).run(timeout=30)
        self.assertFalse(at.exception)
        self.assertIn("智賦香江", at.title[0].value)
        self.assertIn("演示模式", all_markdown(at))
        self.assertIn("請先刪走姓名", all_markdown(at))
        self.assertEqual(at.text_area[0].value, HIGH_TEXT)
        at.text_area[0].set_value("").run()
        at.button[0].click().run()
        self.assertTrue(any(EMPTY_INPUT_MESSAGE in item.value for item in at.warning))
        self.assertNotIn("高度可疑", all_markdown(at))

    def test_too_long_input(self):
        at = AppTest.from_file(str(APP)).run(timeout=30)
        at.text_area[0].set_value("x" * (MAX_INPUT_CHARS + 1)).run()
        at.button[0].click().run()
        self.assertTrue(any(TOO_LONG_MESSAGE in item.value for item in at.warning))

    def test_high_risk_flow_and_mock_honesty(self):
        at = AppTest.from_file(str(APP)).run(timeout=30)
        at.button[0].click().run()
        rendered = all_markdown(at)
        self.assertIn("高度可疑", rendered)
        self.assertIn("演示模式", rendered)
        self.assertIn("模擬守護人提示", rendered)
        self.assertIn("未執行", rendered)
        self.assertNotIn("已完成", rendered)
        self.assertIn("呢個訊息好可疑", rendered)
        self.assertNotIn("絕對安全", rendered)

    def test_risk_switch_covers_check_normal_unknown(self):
        at = AppTest.from_file(str(APP)).run(timeout=30)
        for key, expected in (
            ("check", "需要核實"),
            ("normal", "暫未發現明顯風險"),
            ("unknown", "暫時無法判斷"),
        ):
            at.selectbox[0].set_value(key).run()
            at.button[0].click().run()
            rendered = all_markdown(at)
            self.assertIn(expected, rendered)
            if key != "high":
                self.assertNotIn("模擬守護人提示", rendered)

    def test_custom_input_is_not_analysed(self):
        at = AppTest.from_file(str(APP)).run(timeout=30)
        at.text_area[0].set_value("這是一段不是示範樣本的訊息").run()
        at.button[0].click().run()
        self.assertTrue(any("只支援固定示例" in item.value for item in at.info))
        self.assertNotIn("高度可疑", all_markdown(at))


if __name__ == "__main__":
    unittest.main(verbosity=2)
