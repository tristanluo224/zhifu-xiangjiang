"""C module tests: input validation, A→C integration and Streamlit flow.

Run from the repository root:
    python -B tests/test_ui.py -v
The suite uses A's mock mode, fictitious sample text and no real personal data.
"""
from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from streamlit.testing.v1 import AppTest  # noqa: E402

from ui import formats  # noqa: E402
from ui.backend import analyze_text  # noqa: E402
from ui.mock_data import DEMO_SCENARIOS  # noqa: E402
from ui.texts import (  # noqa: E402
    DEMO_NOTICE,
    EMPTY_INPUT_MESSAGE,
    MAX_INPUT_CHARS,
    TOO_LONG_MESSAGE,
    TOOL_NOT_RUN,
    TOOL_DONE,
    TOOL_FAILED,
    VOICE_NOTE,
    VOICE_UNAVAILABLE,
)
from voice.tts import TTSUnavailable, synthesize_cantonese  # noqa: E402

APP = ROOT / "app.py"
HIGH_TEXT = DEMO_SCENARIOS["high"].input_text
CUSTOM_TEXT = "這是一段不是示範樣本的訊息，請幫我看看。"


def all_markdown(at: AppTest) -> str:
    return "\n".join(item.value for item in at.markdown)


def mock_env() -> dict[str, str]:
    return {
        "MODEL_PROVIDER": "mock",
        "MODEL_API_KEY": "",
        "MODEL_BASE_URL": "",
        "MODEL_NAME": "",
    }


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
        # Shape/level fixtures for D's empty-tool checks, not current defaults.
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

    def test_backend_adapter_returns_a_nine_field_result(self):
        with patch.dict(os.environ, mock_env()):
            result = analyze_text(HIGH_TEXT)
        self.assertEqual(set(result), set(DEMO_SCENARIOS["high"].result))
        self.assertTrue(formats.is_mock_result(result))
        self.assertEqual(result["risk_level"], "HIGH")
        self.assertEqual(result["tool_status"], {
            "url_check": "success",
            "search_scam_db": "success",
            "lookup_official": "success",
        })
        source_types = {item["source_type"] for item in result["evidence"]}
        self.assertTrue({"scam_db", "url_check", "official_source"} <= source_types)
        self.assertTrue(any("HK-SCAM-0002" in item["label"] for item in result["evidence"]))
        self.assertEqual({row["key"] for row in formats.tool_rows(result)}, {
            "url_check", "search_scam_db", "lookup_official",
        })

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
        self.assertEqual(by_key["lookup_official"]["status_label"], TOOL_FAILED)

    def test_tts_input_guards_do_not_need_network(self):
        with self.assertRaises(ValueError):
            synthesize_cantonese("")
        with self.assertRaises(ValueError):
            synthesize_cantonese("x" * 301)


class AppTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, mock_env())
        self.env.start()
        self.addCleanup(self.env.stop)

    def _app(self) -> AppTest:
        return AppTest.from_file(str(APP)).run(timeout=30)

    def test_initial_page_and_empty_input(self):
        at = self._app()
        self.assertFalse(at.exception)
        self.assertIn("智賦香江", at.title[0].value)
        self.assertIn("請先刪走姓名", all_markdown(at))
        self.assertEqual(at.text_area[0].value, HIGH_TEXT)
        self.assertNotIn("證據與來源", all_markdown(at))
        at.text_area[0].set_value("").run()
        with patch("ui.render.analyze_text") as backend:
            at.button[0].click().run()
        backend.assert_not_called()
        self.assertTrue(any(EMPTY_INPUT_MESSAGE in item.value for item in at.warning))
        self.assertNotIn("高度可疑", all_markdown(at))

    def test_too_long_input(self):
        at = self._app()
        at.text_area[0].set_value("x" * (MAX_INPUT_CHARS + 1)).run()
        with patch("ui.render.analyze_text") as backend:
            at.button[0].click().run()
        backend.assert_not_called()
        self.assertTrue(any(TOO_LONG_MESSAGE in item.value for item in at.warning))

    def test_high_risk_flow_uses_backend_result(self):
        expected = analyze_text(HIGH_TEXT)
        at = self._app()
        at.button[0].click().run()
        rendered = all_markdown(at)
        self.assertIn(formats.risk_copy(expected["risk_level"]), rendered)
        self.assertIn(expected["summary"], rendered)
        # A's aligned summary must not be shown twice when it matches the
        # reviewed risk heading. If it differs, both remain visible.
        aligned_summary = expected["summary"].strip().rstrip("。")
        aligned_copy = formats.risk_copy(expected["risk_level"]).strip().rstrip("。")
        if aligned_summary == aligned_copy:
            self.assertEqual(rendered.count(expected["summary"]), 1)
        self.assertIn(DEMO_NOTICE, rendered)
        if formats.is_mock_result(expected):
            self.assertIn("演示模式", rendered)
        for row in formats.tool_rows(expected):
            self.assertIn(row["status_label"], rendered)
        self.assertEqual(
            {row["status"] for row in formats.tool_rows(expected)}, {"success"}
        )
        self.assertIn(TOOL_DONE, rendered)
        if formats.guardian_should_show(expected):
            self.assertIn("模擬守護人提示", rendered)
        self.assertNotIn("只支援固定示例", rendered)
        self.assertNotIn("絕對安全", rendered)

    def test_examples_use_backend_and_clear_stale_results(self):
        at = self._app()
        for key in ("high", "check", "normal", "unknown"):
            with self.subTest(example=key):
                at.selectbox[0].set_value(key).run()
                self.assertNotIn("證據與來源", all_markdown(at))
                expected = analyze_text(DEMO_SCENARIOS[key].input_text)
                at.button[0].click().run()
                rendered = all_markdown(at)
                self.assertIn(formats.risk_copy(expected["risk_level"]), rendered)
                for row in formats.tool_rows(expected):
                    self.assertIn(row["status_label"], rendered)
                    if row["note"]:
                        self.assertIn(row["note"], rendered)
                self.assertEqual(
                    "模擬守護人提示" in rendered,
                    formats.guardian_should_show(expected),
                )

    def test_custom_input_is_analysed_and_hides_old_result(self):
        expected = analyze_text(CUSTOM_TEXT)
        at = self._app()
        at.text_area[0].set_value(CUSTOM_TEXT).run()
        self.assertNotIn("證據與來源", all_markdown(at))
        at.button[0].click().run()
        rendered = all_markdown(at)
        self.assertIn("證據與來源", rendered)
        self.assertIn(formats.risk_copy(expected["risk_level"]), rendered)
        self.assertNotIn("只支援固定示例", rendered)
        at.text_area[0].set_value("另一段文字").run()
        self.assertNotIn("證據與來源", all_markdown(at))

    def test_live_result_hides_demo_banner_and_shows_real_tool_states(self):
        live = {
            "risk_level": "CHECK",
            "summary": "需要核实。",
            "evidence": [
                {
                    "source_type": "url_check",
                    "label": "测试：网址特征",
                    "detail": "测试用结果，未访问网址。",
                    "source_url": None,
                    "confidence": "medium",
                }
            ],
            "recommendations": ["先核实发件人"],
            "voice_text": "呢條訊息需要核實。",
            "guardian_alert": False,
            "limitations": ["测试用结果"],
            "tool_status": {
                "url_check": "success",
                "search_scam_db": "not_run",
                "lookup_official": "failed",
            },
            "is_mock": False,
        }
        with patch("ui.render.analyze_text", return_value=live):
            at = self._app()
            at.button[0].click().run()
        rendered = all_markdown(at)
        self.assertIn("需要核實", rendered)
        self.assertNotIn("演示模式", rendered)
        self.assertIn(TOOL_DONE, rendered)
        self.assertIn(TOOL_FAILED, rendered)
        self.assertIn(TOOL_NOT_RUN, rendered)
        self.assertNotIn("模擬守護人提示", rendered)

    def test_backend_failure_is_safe_and_does_not_echo_input(self):
        at = self._app()
        at.text_area[0].set_value("這段文字不應出現在錯誤提示").run()
        with patch("ui.render.analyze_text", side_effect=RuntimeError("raw-secret-input")):
            at.button[0].click().run()
        self.assertTrue(any(TOOL_FAILED in item.value for item in at.warning))
        rendered = all_markdown(at)
        self.assertNotIn("raw-secret-input", rendered)
        self.assertNotIn("這段文字不應出現在錯誤提示", rendered)
        self.assertNotIn("證據與來源", rendered)

    def test_voice_failure_preserves_text_and_result(self):
        expected = analyze_text(HIGH_TEXT)
        at = self._app()
        at.button[0].click().run()
        with patch("ui.render.synthesize_cantonese", side_effect=TTSUnavailable("offline")):
            at.button(key="c_play_voice").click().run()
        self.assertTrue(any(VOICE_UNAVAILABLE in item.value for item in at.warning))
        self.assertTrue(any(VOICE_NOTE in item.value for item in at.caption))
        self.assertIn(expected["voice_text"], all_markdown(at))
        self.assertIn("證據與來源", all_markdown(at))


if __name__ == "__main__":
    unittest.main(verbosity=2)
